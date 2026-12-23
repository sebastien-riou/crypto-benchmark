/*
 * newlib's system calls for CoreMark and Dhrystone on every target of std_bench.py: output to the target's UART
 * (com_tx), the heap from _end to the stack the linker script reserves. The targets' start-up code calls main and
 * then loops; _exit loops too.
 */
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/stat.h>
#include "bench.h"

int _write(int fd, const char *buf, int len)
{
    (void)fd;
    com_tx(buf, (unsigned int)len);
    return len;
}
__attribute__((weak)) int _read(int fd, char *buf, int len)
{
    (void)fd;
    (void)buf;
    (void)len;
    return 0;
}
int _close(int fd) { (void)fd; return -1; }
int _lseek(int fd, int off, int whence) { (void)fd; (void)off; (void)whence; return 0; }
int _fstat(int fd, struct stat *st) { (void)fd; st->st_mode = S_IFCHR; return 0; }
int _isatty(int fd) { (void)fd; return 1; }
int _getpid(void) { return 1; }
int _kill(int pid, int sig) { (void)pid; (void)sig; errno = EINVAL; return -1; }
void _exit(int code)
{
    (void)code;
    for (;;) {
    }
}
/* the hal.c of some targets has its own (crypto-benchmark's malloc) */
__attribute__((weak)) void *_sbrk(ptrdiff_t incr)
{
    extern uint8_t _end, _estack, _Min_Stack_Size;
    static uint8_t *heap_end;
    const uintptr_t max_heap = (uintptr_t)&_estack - (uintptr_t)&_Min_Stack_Size;
    if (!heap_end) heap_end = &_end;
    if ((uintptr_t)(heap_end + incr) > max_heap) {
        errno = ENOMEM;
        return (void *)-1;
    }
    uint8_t *prev = heap_end;
    heap_end += incr;
    return prev;
}
/* __libc_init_array calls _init (crti.o's, left out with -nostartfiles) */
void _init(void) {}
void _fini(void) {}
