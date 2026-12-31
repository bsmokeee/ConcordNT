// SPDX-License-Identifier: MIT
// Disposable E10 guest only. No samples are exported.
#define WIN32_LEAN_AND_MEAN
#define COBJMACROS
#include <windows.h>
#include <mmsystem.h>
#include <dsound.h>
#include <xaudio2.h>
#include <stdint.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

enum { RATE = 48000, WINDOW = 1024, PERIOD = 64, FRAMES = 3 * RATE };
static const DWORD rate[] = {24000, 48000};
static int16_t samples[2][2 * RATE], monitor[2][FRAMES * 2];
static double tone[PERIOD];

#define HR(call) do { \
    HRESULT hr_ = (call); \
    if (FAILED(hr_)) { fprintf(stderr, "%s: 0x%08lx\n", #call, (unsigned long)hr_); goto done; } \
} while (0)
#define MM(call) do { \
    MMRESULT rc_ = (call); \
    if (rc_) { fprintf(stderr, "%s: %u\n", #call, rc_); goto done; } \
} while (0)

static void generate(void)
{
    for (int i = 0; i < PERIOD; ++i)
        tone[i] = sin(i * 6.283185307179586 / PERIOD);
    // Same 32-sample period at two source rates gives 750 and 1500 Hz.
    for (int c = 0; c < 2; ++c)
        for (DWORD i = 0; i < 2 * rate[c]; ++i)
            samples[c][i] = (int16_t)(6000 * tone[(2 * i) % PERIOD]);
}

// Both channels must have the correct tone during the same window.
static int matches(const int16_t *p, int c)
{
    double energy = 0, x = 0, y = 0;
    for (int i = 0; i < WINDOW; ++i) {
        double value = p[2 * i + c];
        int k = (i * (1 + c)) % PERIOD;
        energy += value * value;
        x += value * tone[k];
        y += value * tone[(k + PERIOD / 4) % PERIOD];
    }
    return energy >= 500.0 * 500 * WINDOW &&
           2 * (x * x + y * y) > 0.9 * 0.9 * WINDOW * energy;
}

static int windows(const int16_t *p)
{
    int count = 0;
    for (int i = 0; i + WINDOW <= FRAMES; i += WINDOW)
        if (matches(p + 2 * i, 0) && matches(p + 2 * i, 1)) ++count;
    return count;
}

static int controls(void)
{
    int16_t *p = monitor[0];
    if (windows(p)) return 0;
    for (int i = 0; i < FRAMES; ++i) {
        p[2 * i] = (int16_t)(6000 * tone[i % PERIOD]);
        p[2 * i + 1] = (int16_t)(6000 * tone[(2 * i) % PERIOD]);
    }
    if (windows(p) != FRAMES / WINDOW) return 0;
    for (int i = 0; i < FRAMES; ++i) p[2 * i + 1] = 0;
    if (windows(p)) return 0;
    for (int i = 0; i < FRAMES; ++i) {
        p[2 * i + 1] = p[2 * i];
        p[2 * i] = (int16_t)(6000 * tone[(2 * i) % PERIOD]);
    }
    if (windows(p)) return 0;
    memset(monitor, 0, sizeof(monitor));
    puts("Reference, silence, missing voice and swapped channels checked");
    return 1;
}

static WAVEFORMATEX mono(int c)
{
    WAVEFORMATEX format = {WAVE_FORMAT_PCM, 1, rate[c], 2 * rate[c], 2, 16, 0};
    return format;
}

static int play_xaudio(void)
{
    IXAudio2 *xa = NULL;
    IXAudio2MasteringVoice *out = NULL, *duplicate = NULL;
    IXAudio2SourceVoice *voices[2] = {0};
    int ok = 0;
    HR(XAudio2Create(&xa, 0, XAUDIO2_DEFAULT_PROCESSOR));
    HR(IXAudio2_CreateMasteringVoice(xa, &out, 2, RATE, 0, NULL, NULL, AudioCategory_GameEffects));
    HRESULT bad = IXAudio2_CreateMasteringVoice(xa, &duplicate, 2, RATE, 0, NULL,
                                                NULL, AudioCategory_GameEffects);
    printf("Duplicate mastering voice 0x%08lx\n", (unsigned long)bad);
    if (bad != XAUDIO2_E_INVALID_CALL) goto done;
    for (int c = 0; c < 2; ++c) {
        WAVEFORMATEX format = mono(c);
        XAUDIO2_BUFFER data = {0};
        data.Flags = XAUDIO2_END_OF_STREAM;
        data.AudioBytes = 4 * rate[c];
        data.pAudioData = (const BYTE *)samples[c];
        float gain[2] = {0, 0};
        gain[c] = 1;
        HR(IXAudio2_CreateSourceVoice(xa, &voices[c], &format, 0, 2, NULL, NULL, NULL));
        HR(IXAudio2SourceVoice_SetOutputMatrix(voices[c], NULL, 1, 2, gain, XAUDIO2_COMMIT_NOW));
        HR(IXAudio2SourceVoice_SubmitSourceBuffer(voices[c], &data, NULL));
    }
    for (int c = 0; c < 2; ++c)
        HR(IXAudio2SourceVoice_Start(voices[c], 0, XAUDIO2_COMMIT_NOW));
    for (int attempt = 0; attempt < 500; ++attempt) {
        UINT32 queued = 0;
        for (int c = 0; c < 2; ++c) {
            XAUDIO2_VOICE_STATE state;
            IXAudio2SourceVoice_GetState(voices[c], &state, 0);
            queued += state.BuffersQueued;
        }
        if (!queued) { ok = 1; break; }
        Sleep(20);
    }
done:
    for (int c = 0; c < 2; ++c)
        if (voices[c]) IXAudio2SourceVoice_DestroyVoice(voices[c]);
    if (out) IXAudio2MasteringVoice_DestroyVoice(out);
    if (xa) IXAudio2_Release(xa);
    return ok;
}

static int play_dsound(void)
{
    IDirectSound8 *sound = NULL;
    IDirectSoundBuffer *buffers[2] = {0};
    int ok = 0;
    HR(DirectSoundCreate8(NULL, &sound, NULL));
    HR(IDirectSound8_SetCooperativeLevel(sound, GetDesktopWindow(), DSSCL_NORMAL));
    for (int c = 0; c < 2; ++c) {
        WAVEFORMATEX format = mono(c);
        DSBUFFERDESC desc = {0};
        desc.dwSize = sizeof(desc);
        desc.dwFlags = DSBCAPS_CTRLPAN | DSBCAPS_GLOBALFOCUS;
        desc.dwBufferBytes = 4 * rate[c];
        desc.lpwfxFormat = &format;
        HR(IDirectSound8_CreateSoundBuffer(sound, &desc, &buffers[c], NULL));
        HRESULT bad = IDirectSoundBuffer_SetPan(buffers[c], DSBPAN_RIGHT + 1);
        printf("Out-of-range pan 0x%08lx\n", (unsigned long)bad);
        if (bad != DSERR_INVALIDPARAM) goto done;
        HR(IDirectSoundBuffer_SetPan(buffers[c], c ? DSBPAN_RIGHT : DSBPAN_LEFT));
        void *p;
        DWORD bytes;
        HR(IDirectSoundBuffer_Lock(buffers[c], 0, desc.dwBufferBytes, &p, &bytes, NULL, NULL, 0));
        if (bytes == desc.dwBufferBytes) memcpy(p, samples[c], bytes);
        HR(IDirectSoundBuffer_Unlock(buffers[c], p, bytes, NULL, 0));
        if (bytes != desc.dwBufferBytes) goto done;
    }
    for (int c = 0; c < 2; ++c) HR(IDirectSoundBuffer_Play(buffers[c], 0, 0, 0));
    for (int attempt = 0; attempt < 500; ++attempt) {
        DWORD status[2];
        for (int c = 0; c < 2; ++c) HR(IDirectSoundBuffer_GetStatus(buffers[c], &status[c]));
        if (!((status[0] | status[1]) & DSBSTATUS_PLAYING)) { ok = 1; break; }
        Sleep(20);
    }
done:
    for (int c = 0; c < 2; ++c)
        if (buffers[c]) IDirectSoundBuffer_Release(buffers[c]);
    if (sound) IDirectSound8_Release(sound);
    return ok;
}

static int measure(int xaudio, int selected)
{
    HWAVEIN input[2] = {0};
    HANDLE event[2] = {0};
    WAVEHDR header[2] = {0};
    WAVEFORMATEX format = {WAVE_FORMAT_PCM, 2, RATE, 4 * RATE, 4, 16, 0};
    UINT id[2] = {0};
    int ok = 0;
    if (waveInGetNumDevs() != 3 || waveOutGetNumDevs() != 3) goto done;
    for (UINT i = 1; i < 3; ++i) {
        WAVEINCAPSW caps = {0};
        MM(waveInGetDevCapsW(i, &caps, sizeof(caps)));
        if (!wcscmp(caps.szPname, L"Monitor of E10A")) id[0] = i;
        if (!wcscmp(caps.szPname, L"Monitor of E10B")) id[1] = i;
    }
    if (!id[0] || !id[1]) goto done;
    for (int c = 0; c < 2; ++c) {
        event[c] = CreateEventW(NULL, FALSE, FALSE, NULL);
        if (!event[c]) goto done;
        MM(waveInOpen(&input[c], id[c], &format, (DWORD_PTR)event[c], 0, CALLBACK_EVENT));
        header[c].lpData = (LPSTR)monitor[c];
        header[c].dwBufferLength = sizeof(monitor[c]);
        MM(waveInPrepareHeader(input[c], &header[c], sizeof(header[c])));
        ResetEvent(event[c]);
        MM(waveInAddBuffer(input[c], &header[c], sizeof(header[c])));
        MM(waveInStart(input[c]));
    }
    if (!(xaudio ? play_xaudio() : play_dsound())) goto done;
    for (int c = 0; c < 2; ++c) {
        if (WaitForSingleObject(event[c], 15000) != WAIT_OBJECT_0 ||
            !(header[c].dwFlags & WHDR_DONE) ||
            header[c].dwBytesRecorded != sizeof(monitor[c])) goto done;
    }
    int hits = windows(monitor[selected]), peak = 0;
    for (int i = 0; i < FRAMES * 2; ++i) {
        int v = abs((int)monitor[1 - selected][i]);
        if (v > peak) peak = v;
    }
    printf("Selected %c matched windows=%d unused peak=%d\n", 'A' + selected, hits, peak);
    ok = hits >= 8 && peak <= 2;
done:
    for (int c = 0; c < 2; ++c) {
        if (input[c]) {
            if (waveInReset(input[c])) ok = 0;
            if ((header[c].dwFlags & WHDR_PREPARED) &&
                waveInUnprepareHeader(input[c], &header[c], sizeof(header[c]))) ok = 0;
            if (waveInClose(input[c])) ok = 0;
        }
        if (event[c]) CloseHandle(event[c]);
    }
    SecureZeroMemory(monitor, sizeof(monitor));
    return ok;
}

int main(int argc, char **argv)
{
    const char *grant = getenv("E10_ALLOW");
    if (!grant || strcmp(grant, "private-monitors-only") ||
        !GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "wine_get_version")) return 77;
    if (argc != 3 || (strcmp(argv[1], "xaudio2_9") && strcmp(argv[1], "dsound")) ||
        (strcmp(argv[2], "A") && strcmp(argv[2], "B"))) return 64;
    generate();
    if (!controls() || FAILED(CoInitializeEx(NULL, COINIT_MULTITHREADED))) return 1;
    int ok = measure(!strcmp(argv[1], "xaudio2_9"), argv[2][0] == 'B');
    CoUninitialize();
    return ok ? 0 : 1;
}
