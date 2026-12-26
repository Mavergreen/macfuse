/* example-compat.h -- force-included into libfuse 3's example/passthrough.c for
 * Mac OS X 10.9. Upstream's meson does not build the examples on darwin, and
 * passthrough.c uses O_DIRECT, which no macOS has. Recaulk supplies the *at()
 * calls it uses (openat, mkdirat, and from 20261225 mkfifoat and mknodat). */
#ifndef MACFUSE_EXAMPLE_COMPAT_H
#define MACFUSE_EXAMPLE_COMPAT_H
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
/* macOS has no O_DIRECT (it has F_NOCACHE); 0 makes the direct_io branch dead. */
#ifndef O_DIRECT
#define O_DIRECT 0
#endif
#endif
