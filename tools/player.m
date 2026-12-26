// A window for the Brainfuck program. It shows frames and sends keys and time.
// Usage: player [WAD]. The compiled Brainfuck program is "doom" in the app's resources or next to the player.
#import <Cocoa/Cocoa.h>
#import <Carbon/Carbon.h>
#include <pthread.h>
#include "layout.h"
static uint8_t pal[768], px[64000], rgba[256000], evq[512]; static int evn; static FILE *rd; static int wr; static NSData *wad;
static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER; static int frames;
static int held; static double turn;
static void key(int down, int k) { if (!k && down != 3) return; pthread_mutex_lock(&mu); if (evn < 200) { evq[2 * evn] = down; evq[2 * evn + 1] = k; evn++; } pthread_mutex_unlock(&mu); }
static int map(NSEvent *e) {
    switch (e.keyCode) { case kVK_LeftArrow: return 0xac; case kVK_RightArrow: return 0xae; case kVK_UpArrow: case kVK_ANSI_W: return 0xad; case kVK_DownArrow: case kVK_ANSI_S: return 0xaf;
        case kVK_ANSI_A: return 0xa0; case kVK_ANSI_D: return 0xa1; case kVK_Space: case kVK_ANSI_E: return 0xa2; case kVK_ANSI_F: return 0xa3; case kVK_Escape: return 27; case kVK_Return: return 13; case kVK_Tab: return 9; case kVK_Delete: return 127; }
    NSString *s = e.charactersIgnoringModifiers.lowercaseString; return s.length && [s characterAtIndex:0] < 127 ? [s characterAtIndex:0] : 0; }
static void hold(int on) { if (on == held) return; held = on; CGAssociateMouseAndMouseCursorPosition(!on); if (on) [NSCursor hide]; else { [NSCursor unhide]; key(3, 0); key(0, 0xa2); } }
@interface V : NSView @end
@implementation V
- (BOOL)acceptsFirstResponder { return YES; }
// The mouse turns only while the window holds the pointer. Escape gives it back.
- (BOOL)acceptsFirstMouse:(NSEvent *)e { return NO; }
- (void)turn:(NSEvent *)e { if (held) { pthread_mutex_lock(&mu); turn += e.deltaX * 3; pthread_mutex_unlock(&mu); } }
- (void)mouseMoved:(NSEvent *)e { [self turn:e]; }
- (void)mouseDragged:(NSEvent *)e { [self turn:e]; }
- (void)rightMouseDragged:(NSEvent *)e { [self turn:e]; }
- (void)mouseDown:(NSEvent *)e { if (held) key(3, 1); else hold(1); }
- (void)mouseUp:(NSEvent *)e { if (held) key(3, 0); }
- (void)rightMouseDown:(NSEvent *)e { if (held) key(1, 0xa2); }
- (void)rightMouseUp:(NSEvent *)e { if (held) key(0, 0xa2); }
- (void)keyDown:(NSEvent *)e { if (e.keyCode == kVK_Escape) hold(0); if (!e.isARepeat) key(1, map(e)); }
- (void)keyUp:(NSEvent *)e { key(0, map(e)); }
- (void)flagsChanged:(NSEvent *)e { static NSUInteger old; NSUInteger f = e.modifierFlags;
    if ((f ^ old) & NSEventModifierFlagControl) key(!!(f & NSEventModifierFlagControl), 0xa3);
    if ((f ^ old) & NSEventModifierFlagShift) key(!!(f & NSEventModifierFlagShift), 0xb6); old = f; }
- (void)drawRect:(NSRect)r {
    CGColorSpaceRef cs = CGColorSpaceCreateDeviceRGB(); pthread_mutex_lock(&mu);
    CGContextRef c = CGBitmapContextCreate(rgba, 320, 200, 8, 1280, cs, kCGImageAlphaNoneSkipLast); CGImageRef i = CGBitmapContextCreateImage(c); pthread_mutex_unlock(&mu);
    CGContextRef g = NSGraphicsContext.currentContext.CGContext; CGContextSetInterpolationQuality(g, kCGInterpolationNone); CGContextDrawImage(g, self.bounds, i);
    CGImageRelease(i); CGContextRelease(c); CGColorSpaceRelease(cs); }
@end
static V *view;
static double now(void) { return CACurrentMediaTime() * 1000; }
static void all(const void *p, size_t n) { const char *c = p; while (n) { ssize_t k = write(wr, c, n); if (k <= 0) exit(0); c += k; n -= k; } }
// The program reads chunks: a length byte, a 3-byte address, then the data. A zero ends the list.
static void chunks(uint32_t at, const uint8_t *d, size_t n) {
    NSMutableData *o = [NSMutableData data];
    for (size_t i = 0; i < n; i += 255) { int k = MIN(255, n - i); uint32_t a = at + (uint32_t)i; uint8_t h[4] = {k, a, a >> 8, a >> 16}; [o appendBytes:h length:4]; [o appendBytes:d + i length:k]; }
    all(o.bytes, o.length); }
static void *pump(void *arg) {
    uint32_t size = (uint32_t)wad.length; uint8_t end = 0; chunks(SIZE_AT, (uint8_t *)&size, 4); chunks(WAD_AT, wad.bytes, size); all(&end, 1);
    int c; double last = now(), due = last, busy = 0, t0 = last;
    while ((c = getc(rd)) != EOF) {
        if (c != 1) { putchar(c); if (c == '\n') fflush(stdout); continue; }
        if (getc(rd) == 1) fread(pal, 1, 768, rd);
        fread(px, 1, 64000, rd); busy += now() - t0;
        pthread_mutex_lock(&mu); for (int i = 0; i < 64000; i++) { memcpy(rgba + 4 * i, pal + 3 * px[i], 3); rgba[4 * i + 3] = 255; } pthread_mutex_unlock(&mu);
        dispatch_async(dispatch_get_main_queue(), ^{ view.needsDisplay = YES; });
        due += 1000.0 / 35; double w = due - now(); if (w > 0) usleep(w * 1000); else due = now();
        if (++frames % 35 == 0) { double ms = busy / 35; busy = 0; dispatch_async(dispatch_get_main_queue(), ^{ view.window.title = [NSString stringWithFormat:@"BF DOOM, %.1f ms of Brainfuck per frame (%@)", ms, held ? @"Escape frees the mouse" : @"click to use the mouse"]; }); }
        t0 = now(); int dt = (int)(t0 - last); last += dt; if (dt > 1000) dt = 1000;
        uint8_t m[515]; pthread_mutex_lock(&mu); int d = (int)turn; turn -= d; while (d && evn < 250) { int s = MAX(-127, MIN(127, d)); evq[2 * evn] = 2; evq[2 * evn + 1] = s; evn++; d -= s; }
        m[0] = dt; m[1] = dt >> 8; m[2] = evn; memcpy(m + 3, evq, 2 * evn); int n = 3 + 2 * evn; evn = 0; pthread_mutex_unlock(&mu); all(m, n);
    }
    exit(0);
}
static void alert(NSString *t, NSString *m) { NSAlert *a = [NSAlert new]; a.messageText = t; a.informativeText = m; [a runModal]; }
static BOOL take(NSString *path) {
    NSData *d = path ? [NSData dataWithContentsOfFile:path] : nil;
    if (d.length < 12 || memcmp(d.bytes, "IWAD", 4) || d.length > 8 << 20) return NO;
    wad = d; [NSUserDefaults.standardUserDefaults setObject:path forKey:@"wad"]; return YES; }
static BOOL bundled(void) { NSString *p = [NSBundle.mainBundle pathForResource:@"doom1" ofType:@"wad"]; NSData *d = p ? [NSData dataWithContentsOfFile:p] : nil; if (d.length < 12) return NO; wad = d; return YES; }
@interface Del : NSObject <NSApplicationDelegate> @end
@implementation Del
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)a { return YES; }
- (void)included:(id)s { [NSUserDefaults.standardUserDefaults removeObjectForKey:@"wad"]; alert(@"Done", @"BF DOOM will use the included game file the next time you open it."); }
- (void)other:(id)s { NSOpenPanel *p = [NSOpenPanel openPanel]; p.message = @"Choose a Doom IWAD of at most 8 MB"; if ([p runModal] != NSModalResponseOK) return;
    if (take(p.URL.path)) alert(@"Done", @"BF DOOM will use this file the next time you open it."); else alert(@"That file does not work", @"Choose a Doom IWAD of at most 8 MB."); }
- (void)applicationDidResignActive:(NSNotification *)n { hold(0); }
- (void)applicationDidFinishLaunching:(NSNotification *)n {
    [NSApp activateIgnoringOtherApps:YES]; NSArray *args = NSProcessInfo.processInfo.arguments;
    BOOL ok = args.count > 1 && take(args[1]); if (!ok) ok = take([NSUserDefaults.standardUserDefaults stringForKey:@"wad"]);
    if (!ok) ok = bundled();
    if (!ok) alert(@"BF DOOM needs doom1.wad", @"This is the data file from the free shareware version of Doom. Choose it in the next window. You only need to do this once.");
    while (!ok) { NSOpenPanel *p = [NSOpenPanel openPanel]; p.message = @"Choose doom1.wad"; if ([p runModal] != NSModalResponseOK) exit(0);
        ok = take(p.URL.path); if (!ok) alert(@"That file does not work", @"Choose a Doom IWAD of at most 8 MB. The shareware doom1.wad is about 4 MB."); }
    NSString *prog = [NSBundle.mainBundle pathForResource:@"doom" ofType:nil]; if (!prog) prog = [[NSBundle.mainBundle.executablePath stringByDeletingLastPathComponent] stringByAppendingPathComponent:@"doom"];
    const char *path = prog.fileSystemRepresentation; int a[2], b[2]; pipe(a); pipe(b);
    if (!fork()) { dup2(a[0], 0); dup2(b[1], 1); close(a[0]); close(a[1]); close(b[0]); close(b[1]); execl(path, path, NULL); _exit(1); }
    close(a[0]); close(b[1]); wr = a[1]; rd = fdopen(b[0], "rb");
    NSWindow *w = [[NSWindow alloc] initWithContentRect:NSMakeRect(0, 0, 960, 720) styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable | NSWindowStyleMaskMiniaturizable backing:NSBackingStoreBuffered defer:NO];
    w.releasedWhenClosed = NO; w.title = @"BF DOOM"; w.contentAspectRatio = NSMakeSize(4, 3); view = [V new]; w.contentView = view; w.acceptsMouseMovedEvents = YES; [w center]; [w makeKeyAndOrderFront:nil]; [w makeFirstResponder:view];
    pthread_t t; pthread_create(&t, 0, pump, 0); }
@end
int main(void) {
    signal(SIGPIPE, SIG_IGN); NSApplication *app = NSApplication.sharedApplication; app.activationPolicy = NSApplicationActivationPolicyRegular; static Del *d; d = [Del new]; app.delegate = d;
    NSMenu *bar = [NSMenu new], *m = [NSMenu new]; NSMenuItem *it = [NSMenuItem new]; [bar addItem:it]; [m addItemWithTitle:@"Use Another Game File…" action:@selector(other:) keyEquivalent:@""].target = d; [m addItemWithTitle:@"Use Included Game File" action:@selector(included:) keyEquivalent:@""].target = d; [m addItemWithTitle:@"Quit" action:@selector(terminate:) keyEquivalent:@"q"]; it.submenu = m; app.mainMenu = bar;
    [app run]; }
