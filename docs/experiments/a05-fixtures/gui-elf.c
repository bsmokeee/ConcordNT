/* SPDX-License-Identifier: MIT */
/* Original A05 Xlib window fixture. Requires an authorized X11/Xwayland session. */
#include <X11/Xlib.h>
#include <stdio.h>

int main(void)
{
    const char title[] = "ConcordNT A05 GUI";
    const char marker[] = "A05: interactive window";
    Display *display = XOpenDisplay(NULL);
    if (!display) {
        fputs("fixture: no display\n", stderr);
        return 2;
    }
    int screen = DefaultScreen(display);
    Window window = XCreateSimpleWindow(display, RootWindow(display, screen),
                                        20, 20, 420, 180, 1,
                                        BlackPixel(display, screen), WhitePixel(display, screen));
    XStoreName(display, window, title);
    Atom protocols = XInternAtom(display, "WM_PROTOCOLS", False);
    Atom close = XInternAtom(display, "WM_DELETE_WINDOW", False);
    if (!XSetWMProtocols(display, window, &close, 1)) {
        XDestroyWindow(display, window);
        XCloseDisplay(display);
        return 3;
    }
    XSelectInput(display, window, ExposureMask | StructureNotifyMask);
    GC gc = XCreateGC(display, window, 0, NULL);
    if (!gc) {
        XDestroyWindow(display, window);
        XCloseDisplay(display);
        return 4;
    }
    XSetForeground(display, gc, BlackPixel(display, screen));
    XMapWindow(display, window);
    int alive = 1;
    while (alive) {
        XEvent event;
        XNextEvent(display, &event);
        if (event.type == Expose && event.xexpose.count == 0)
            XDrawString(display, window, gc, 20, 32, marker, (int)sizeof marker - 1);
        else if (event.type == ClientMessage && event.xclient.message_type == protocols &&
                 event.xclient.format == 32 && (Atom)event.xclient.data.l[0] == close) {
            XDestroyWindow(display, window);
            alive = 0;
        } else if (event.type == DestroyNotify && event.xdestroywindow.window == window)
            alive = 0;
    }
    XFreeGC(display, gc);
    XCloseDisplay(display);
    return 0;
}
