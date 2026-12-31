// SPDX-License-Identifier: MIT
// Disposable Linux guest only. No audio samples leave the guest.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmsystem.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

enum { RATE = 48000, PERIOD = 64, BLOCK = 1024, CHANNELS = 2, NAMED = 1 };
static int16_t playback[2 * RATE * CHANNELS], capture[3 * RATE * CHANNELS];
static double tone[PERIOD];

static void generate(void)
{
    for (int i = 0; i < PERIOD; ++i)
        tone[i] = sin(i * 6.283185307179586 / PERIOD);
    for (int i = 0; i < 2 * RATE; ++i) {
        // Alternate 750 and 1500 Hz every quarter second.
        int step = 1 + (i / (RATE / 4)) % 2;
        int16_t value = (int16_t)(6000 * tone[(i * step) % PERIOD]);
        playback[2 * i] = playback[2 * i + 1] = value;
    }
}

// Phase-independent normalized projection onto each tone. An integral
// number of periods makes the two reference vectors orthogonal.
static int classify(const int16_t *p, int channel)
{
    double energy = 0, x[2] = {0}, y[2] = {0};
    for (int i = 0; i < BLOCK; ++i) {
        double sample = p[i * CHANNELS + channel];
        energy += sample * sample;
        for (int k = 0; k < 2; ++k) {
            int phase = (i * (1 + k)) % PERIOD;
            x[k] += sample * tone[phase];
            y[k] += sample * tone[(phase + PERIOD / 4) % PERIOD];
        }
    }
    if (energy < 500.0 * 500 * BLOCK) return 0;
    for (int k = 0; k < 2; ++k)
        if (2 * (x[k] * x[k] + y[k] * y[k]) > 0.9 * 0.9 * energy * BLOCK)
            return k + 1;
    return 0;
}

static int score(const int16_t *data, size_t frames)
{
    int hits[3] = {0}, order = 0;
    for (size_t i = 0; i + BLOCK <= frames; i += BLOCK) {
        const int16_t *p = data + i * CHANNELS;
        int id = classify(p, 0);
        if (!id || id != classify(p, 1)) continue;
        ++hits[id];
        if (id == 1 + order % 2) ++order;
    }
    printf("Matched stereo blocks 750=%d 1500=%d ordered=%d\n", hits[1], hits[2], order);
    return hits[1] >= 4 && hits[2] >= 4 && order >= 4;
}

static int controls(void)
{
    if (score(capture, 3 * RATE)) return 0;
    for (int i = 0; i < 3 * RATE; ++i)
        capture[2 * i] = capture[2 * i + 1] = (int16_t)(6000 * tone[(i * 3) % PERIOD]);
    int ok = !score(capture, 3 * RATE) && score(playback, 2 * RATE);
    memset(capture, 0, sizeof(capture));
    return ok;
}

#define CHECK(call) do { \
    MMRESULT err_ = (call); \
    if (err_) { fprintf(stderr, "%s returned %u\n", #call, err_); goto done; } \
} while (0)

static int loop(void)
{
    WAVEFORMATEX format = {WAVE_FORMAT_PCM, CHANNELS, RATE, RATE * 4, 4, 16, 0};
    WAVEHDR in = {0}, out = {0};
    HWAVEIN source = NULL;
    HWAVEOUT sink = NULL;
    HANDLE got = CreateEventW(NULL, FALSE, FALSE, NULL);
    HANDLE sent = CreateEventW(NULL, FALSE, FALSE, NULL);
    int result = 1;
    if (!got || !sent) goto done;
    in.lpData = (LPSTR)capture;
    in.dwBufferLength = sizeof(capture);
    out.lpData = (LPSTR)playback;
    out.dwBufferLength = sizeof(playback);
    CHECK(waveOutOpen(&sink, NAMED, &format, (DWORD_PTR)sent, 0, CALLBACK_EVENT));
    CHECK(waveInOpen(&source, NAMED, &format, (DWORD_PTR)got, 0, CALLBACK_EVENT));
    CHECK(waveOutPrepareHeader(sink, &out, sizeof(out)));
    CHECK(waveInPrepareHeader(source, &in, sizeof(in)));
    ResetEvent(got);
    ResetEvent(sent);
    CHECK(waveInAddBuffer(source, &in, sizeof(in)));
    CHECK(waveInStart(source));
    CHECK(waveOutWrite(sink, &out, sizeof(out)));
    if (WaitForSingleObject(sent, 20000) != WAIT_OBJECT_0 || !(out.dwFlags & WHDR_DONE) ||
        WaitForSingleObject(got, 20000) != WAIT_OBJECT_0 || !(in.dwFlags & WHDR_DONE) ||
        in.dwBytesRecorded != sizeof(capture)) {
        fprintf(stderr, "Incomplete stream, bytes=%lu\n", in.dwBytesRecorded);
        goto done;
    }
    printf("Playback complete, monitor bytes=%lu\n", in.dwBytesRecorded);
    if (score(capture, 3 * RATE)) result = 0;
done:
    if (source) {
        if (waveInReset(source)) result = 1;
        if ((in.dwFlags & WHDR_PREPARED) && waveInUnprepareHeader(source, &in, sizeof(in))) result = 1;
        if (waveInClose(source)) result = 1;
    }
    if (sink) {
        if (waveOutReset(sink)) result = 1;
        if ((out.dwFlags & WHDR_PREPARED) && waveOutUnprepareHeader(sink, &out, sizeof(out))) result = 1;
        if (waveOutClose(sink)) result = 1;
    }
    if (got) CloseHandle(got);
    if (sent) CloseHandle(sent);
    SecureZeroMemory(capture, sizeof(capture));
    return result;
}

int main(int argc, char **argv)
{
    const char *grant = getenv("D02_ALLOW");
    if (!grant || strcmp(grant, "private-monitor-only") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version"))
        return 77;
    if (argc != 2 || (strcmp(argv[1], "missing") && strcmp(argv[1], "loop"))) return 64;
    UINT nout = waveOutGetNumDevs(), nin = waveInGetNumDevs();
    WAVEOUTCAPSW speaker = {0};
    WAVEINCAPSW mic = {0};
    printf("Outputs=%u inputs=%u\n", nout, nin);
    // winepulse adds a default alias before each real Pulse endpoint.
    if (nout != 2 || nin != 2) return 65;
    if (!strcmp(argv[1], "missing")) {
        MMRESULT a = waveOutGetDevCapsW(nout, &speaker, sizeof(speaker));
        MMRESULT b = waveInGetDevCapsW(nin, &mic, sizeof(mic));
        fprintf(stderr, "Missing device results out=%u in=%u\n", a, b);
        return (a == MMSYSERR_BADDEVICEID && b == MMSYSERR_BADDEVICEID) ? 66 : 1;
    }
    if (waveOutGetDevCapsW(0, &speaker, sizeof(speaker)) ||
        waveInGetDevCapsW(0, &mic, sizeof(mic))) return 67;
    if (wcscmp(speaker.szPname, L"PulseAudio Output") || wcscmp(mic.szPname, L"PulseAudio Input")) {
        fprintf(stderr, "Unexpected default aliases, refusing capture\n");
        return 68;
    }
    if (waveOutGetDevCapsW(NAMED, &speaker, sizeof(speaker)) ||
        waveInGetDevCapsW(NAMED, &mic, sizeof(mic))) return 67;
    if (wcscmp(speaker.szPname, L"D02Loop") || wcscmp(mic.szPname, L"Monitor of D02Loop")) {
        fprintf(stderr, "Unexpected endpoint names, refusing capture\n");
        return 68;
    }
    puts("Selected D02Loop and Monitor of D02Loop");
    generate();
    if (!controls()) return 69;
    return loop();
}
