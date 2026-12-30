/* SPDX-License-Identifier: MIT */
/* D01 Xlib peer, extended from the original A05 window. */
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/keysym.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static Atom clip, targets, utf8, plain;

static void serve(Display *d, XSelectionRequestEvent *q, const char *text)
{
    Atom property = q->property ? q->property : q->target;
    XEvent reply = {0};
    reply.xselection = (XSelectionEvent) {
        .type = SelectionNotify, .display = d, .requestor = q->requestor,
        .selection = q->selection, .target = q->target, .time = q->time
    };
    Atom types[] = {targets, utf8, XA_STRING, plain};
    if (q->selection == clip && q->target == targets) {
        XChangeProperty(d, q->requestor, property, XA_ATOM, 32, PropModeReplace,
                        (unsigned char *)types, 4);
        reply.xselection.property = property;
    } else if (q->selection == clip &&
               (q->target == utf8 || q->target == XA_STRING || q->target == plain)) {
        XChangeProperty(d, q->requestor, property, q->target, 8, PropModeReplace,
                        (const unsigned char *)text, strlen(text));
        reply.xselection.property = property;
    }
    XSendEvent(d, q->requestor, False, 0, &reply);
}

int main(int argc, char **argv)
{
    if (argc != 3 || !*argv[1] || !*argv[2] || !strcmp(argv[1], argv[2])) return 2;
    setvbuf(stdout, NULL, _IONBF, 0);
    Display *d = XOpenDisplay(NULL);
    if (!d) return 3;
    Window w = XCreateSimpleWindow(d, DefaultRootWindow(d), 20, 20, 420, 180,
                                   1, 0, WhitePixel(d, DefaultScreen(d)));
    XStoreName(d, w, "D01-Linux");
    unsigned long pid = getpid();
    XChangeProperty(d, w, XInternAtom(d, "_NET_WM_PID", False), XA_CARDINAL,
                    32, PropModeReplace, (unsigned char *)&pid, 1);
    Atom protocols = XInternAtom(d, "WM_PROTOCOLS", False);
    Atom close = XInternAtom(d, "WM_DELETE_WINDOW", False);
    Atom result = XInternAtom(d, "D01_RESULT", False);
    clip = XInternAtom(d, "CLIPBOARD", False);
    targets = XInternAtom(d, "TARGETS", False);
    utf8 = XInternAtom(d, "UTF8_STRING", False);
    plain = XInternAtom(d, "text/plain;charset=utf-8", False);
    if (!XSetWMProtocols(d, w, &close, 1)) return 4;
    XSelectInput(d, w, StructureNotifyMask | FocusChangeMask | ButtonPressMask | KeyPressMask);
    XMapWindow(d, w);
    int pending = 0, owned = 0;
    for (;;) {
        XEvent e;
        XNextEvent(d, &e);
        switch (e.type) {
        case MapNotify: puts("shown"); break;
        case FocusIn: puts("in"); break;
        case FocusOut: puts("out"); break;
        case ButtonPress: if (e.xbutton.button == Button1) puts("click"); break;
        case MappingNotify: XRefreshKeyboardMapping(&e.xmapping); break;
        case KeyPress: {
            KeySym key = XLookupKeysym(&e.xkey, 0);
            if (key == XK_F1) {
                XSetSelectionOwner(d, clip, w, CurrentTime);
                if (XGetSelectionOwner(d, clip) != w) return 5;
                owned = 1;
                puts("F1 sent");
            }
            if (key == XK_F2) {
                Window owner = XGetSelectionOwner(d, clip);
                if (owned || !owner || owner == w || pending) return 6;
                pending = 1;
                XConvertSelection(d, clip, utf8, result, w, CurrentTime);
            }
            break;
        }
        case SelectionRequest: serve(d, &e.xselectionrequest, argv[1]); break;
        case SelectionClear: owned = 0; puts("lost"); break;
        case SelectionNotify: {
            Atom type;
            int format;
            unsigned long count, left;
            unsigned char *p = NULL;
            if (!pending || e.xselection.property != result || e.xselection.selection != clip ||
                e.xselection.target != utf8 ||
                XGetWindowProperty(d, w, result, 0, 256, True, utf8, &type, &format,
                                   &count, &left, &p) != Success ||
                type != utf8 || format != 8 || left || count != strlen(argv[2]) ||
                !p || memcmp(p, argv[2], count)) return 7;
            XFree(p);
            pending = 0;
            puts("F2 read");
            break;
        }
        case ClientMessage:
            if (e.xclient.message_type == protocols && (Atom)e.xclient.data.l[0] == close) {
                puts("close");
                XDestroyWindow(d, w);
            }
            break;
        case DestroyNotify: puts("destroy"); XCloseDisplay(d); return 0;
        }
    }
}
