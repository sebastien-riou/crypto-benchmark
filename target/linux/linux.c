#define _XOPEN_SOURCE
#define _GNU_SOURCE
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <termios.h>
#include <unistd.h>
#include <time.h>
#include <errno.h> 
#include <signal.h>

#include <sys/types.h>
#include <sys/stat.h>

#include "type.h"
#include "error.h"

#ifdef _WIN32
#include <intrin.h>
#else
#include <x86intrin.h>
#endif

static int create_virtual_com_port(){
  const int BAUDRATE = B115200;
  int fd;
  fd = open("/dev/ptmx", O_RDWR | O_NOCTTY);
  if (fd == -1) {
    printf("error opening file\n");
    return -1;
  }

  grantpt(fd);
  unlockpt(fd);

  char* pts_name = ptsname(fd);
  printf("ptsname: %s\n",pts_name);
  struct termios newtio;
  memset(&newtio, 0, sizeof(newtio));
  struct termios oldtio;
  tcgetattr(fd, &oldtio);

  newtio = oldtio;
  newtio.c_cflag = CS8 | CLOCAL | CREAD;
  newtio.c_iflag = 0;
  newtio.c_oflag = 0;
  newtio.c_lflag = 0;
  newtio.c_cc[VMIN] = 1;
  newtio.c_cc[VTIME] = 0;
  tcflush(fd, TCIFLUSH);
  cfsetispeed(&newtio, BAUDRATE);
  cfsetospeed(&newtio, BAUDRATE);
  tcsetattr(fd, TCSANOW, &newtio);
  return fd;
}

void write_file(const char*name, const void*const buf, size_t size){
    FILE *fd = fopen(name,"wb");
    if(!fd){
      printf("Could not create file '%s' for write\n",name);
      abort();
    }
    fwrite(buf,size,1,fd);
    fclose(fd);
}

void read_file(const char*name, void*const buf, size_t*size){
    FILE *fd = fopen(name,"rb");
    if(!fd){
      *size=0;
      return;
    }
    int ch;
    uint8_t*buf8 = (uint8_t*)buf;
    size_t cnt=0;
    while(EOF != (ch = fgetc(fd))){
        if(*size == cnt) {
            printf("file too big: %s\n",name);
            abort();
        }
        *buf8++ = ch;
        cnt++;
    }
    *size = cnt;
    fclose(fd);
}

static int com_port = 0; 
static unsigned int button_sampling_cnt = 0;
static bool test_mode = 0;
static bool printf_as_uart = 0;

//Application level HAL
void com_tx(const void *const buf, unsigned int size){
  if(printf_as_uart){
    printf("\nUART_TX %u: ",size);
    const uint8_t*buf8 = (const uint8_t*)buf;
    for(unsigned int i = 0;i<size;i++){
      printf("%02x ",buf8[i]);
    }
    printf("\n");
  } else {
    int status = write(com_port,buf,size);
    (void)status;
  }
}
void com_rx(void *const buf, unsigned int size){
  uint8_t*const buf8 = (uint8_t*const)buf;
  uint8_t inputbyte;
  for(unsigned int i=0;i<size;i++){
    while(read(com_port, &inputbyte, 1) != 1){
      i=0;//com is broken, reset the buffer
      sleep(1);
    };
    buf8[i] = inputbyte;
  }
}
void init(int argc, const char*argv[]){
  for(int i=1;i<argc;i++){
    const char*test_mode_str = "--test-mode";
    if(0==memcmp(argv[i],test_mode_str,strlen(test_mode_str)+1)){
      test_mode = 1;
      continue;
    }
    const char*printf_str = "--printf";
    if(0==memcmp(argv[i],printf_str,strlen(printf_str)+1)){
      printf_as_uart = 1;
      continue;
    }
    printf("ERROR unsupported command line argument: '%s'\n",argv[i]);
    abort();
  }
  if(0==printf_as_uart){
    com_port = create_virtual_com_port();
    uint8_t tmp;
    com_rx(&tmp, 1);
  }
}
void led1(bool on){
  printf("led1: %d\n",on);
}
bool button(){
  static unsigned int test_cnt = 0;
  printf("button sampling %d,press 1/0: ",button_sampling_cnt++);
  uint8_t c=0;
  if(!test_mode){
    c = getchar();getchar();
    if('T' == c){
      //test mode: always answer pattern 0,1,0
      test_mode = 1;
    }
  }
  if(test_mode){
    if((test_cnt % 3) == 1) c = '1';
    else c = '0';
    test_cnt++;
  }
  bool button = '1' == c;
  printf(" --> %d\n",button);
  return button;
}

void delay_ms(unsigned int ms){
  struct timespec ts;
  int res;

  ts.tv_sec = ms / 1000;
  ts.tv_nsec = (ms % 1000) * 1000000;

  do {
      res = nanosleep(&ts, &ts);
  } while (res && errno == EINTR);
}
uint64_t LBMK_get_cpu_timestamp(){
  return __rdtsc();
}
//the time stamp counter is 64 bits wide: lean-benchmark then measures calls longer than 2^32 ticks (by default it
//takes the counter for a 32-bit one and computes durations modulo 2^32)
unsigned int LBMK_cpu_timestamp_bits(){
  return 64;
}
//heap use for lean-benchmark: ../../common/lbmk_heap.c (CMakeLists.txt)
void randombytes(uint8_t *out, size_t outlen) {
  printf("ERROR: randombytes called\n");
  fflush(stdout);
  abort();
}

