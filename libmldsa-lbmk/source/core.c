#include <setjmp.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "lbmk.h"

static jmp_buf main_exception_ctx;
static jmp_buf*exception_ctx = &main_exception_ctx;
jmp_buf*get_exception_ctx(){
  return exception_ctx;
}
jmp_buf*set_exception_ctx(jmp_buf*new_exception_ctx){
  jmp_buf*old = exception_ctx;
  exception_ctx = new_exception_ctx;
  return old;
}
void throw_exception(uint32_t err_code){
  longjmp(*exception_ctx,err_code);
}

#define ERROR_LIB_INIT      0x01000000
#define ERROR_KEY_GEN       0x10000000
#define ERROR_SIGN          0x20000000
#define ERROR_VERIFY        0x30000000
#define ERROR_PSET          0x40000000
#define ERROR_SANITY_CHECK  0x50000000
#define ERROR_MISC          0xFFF00000
#define ERROR_PUBLIC_KEY    0x00000001
#define ERROR_PRIVATE_KEY   0x00000002
#define ERROR_PREPARED      0x00000003

#define ERROR_NOT_IMPLEMENTED 1

#define MLDSA44_SECRETKEYBYTES 2560
#define MLDSA44_PUBLICKEYBYTES 1312
#define MLDSA44_BYTES 2420

#define MLDSA65_SECRETKEYBYTES 4032
#define MLDSA65_PUBLICKEYBYTES 1952
#define MLDSA65_BYTES 3309

#define MLDSA87_SECRETKEYBYTES 4896
#define MLDSA87_PUBLICKEYBYTES 2592
#define MLDSA87_BYTES 4627

#define xstr(s) str(s)
#define str(s) #s

#define CONCAT_INNER(x,y) x ## y
#define CONCAT(x,y) CONCAT_INNER(x,y)
#define CAT3(x,y,z) CONCAT(x,CONCAT(y,z))
#define CAT(a,...) CAT_IMPL(a, __VA_ARGS__)
#define CAT_IMPL(a,...) a ## __VA_ARGS__

#define NELEM(x) (sizeof((x)) / sizeof((x)[0]))

//PSET
#ifndef PSET
#define PSET 44
#endif

#define DSA_PRIVATE_KEY_SIZE CAT3(MLDSA,PSET,_SECRETKEYBYTES)
#define DSA_PUBLIC_KEY_SIZE CAT3(MLDSA,PSET,_PUBLICKEYBYTES)
#define DSA_SIG_SIZE CAT3(MLDSA,PSET,_BYTES)

#define IMPL_STUB 1
#define IMPL_PQCLE 2
#define IMPL_PQCRYSTALS_LOWRAM 3
#define IMPL_STM32PQC 4
#define IMPL_WOLFSSL 5
#define IMPL_PQRV 6
#define IMPL_EXTERNAL 7
#define IMPL_MLDSA_NATIVE 8
#define IMPL_PQM4 9
#define MLDSA_LIB_INDEX CAT(IMPL_,MLDSA_LIB)

#if MLDSA_LIB_INDEX == IMPL_STUB
  #include "impl_stub.h"
#elif MLDSA_LIB_INDEX == IMPL_PQCLE
  #include "impl_umldsa.h"
#elif MLDSA_LIB_INDEX == IMPL_PQCRYSTALS_LOWRAM
  #include "impl_pqcrystals_lowram.h"
#elif MLDSA_LIB_INDEX == IMPL_STM32PQC
  #include "impl_stm32pqc.h"
#elif MLDSA_LIB_INDEX == IMPL_WOLFSSL
  #include "impl_wolfssl.h"
#elif MLDSA_LIB_INDEX == IMPL_PQRV
  #include "impl_pqrv.h"
#elif MLDSA_LIB_INDEX == IMPL_MLDSA_NATIVE
  #include "impl_mldsa_native.h"
#elif MLDSA_LIB_INDEX == IMPL_PQM4
  #include "impl_pqm4.h"
#elif MLDSA_LIB_INDEX == IMPL_EXTERNAL
  //in the folder of the external library (see EXTERNAL_LIBRARIES.md)
  #include "impl_mldsa.h"
#else
  #error "No implementation defined. To fix this, you need to define MLDSA_LIB"
#endif

//size of the stack area in which the stack usage is measured, an implementation can increase it
#ifndef DSA_MAX_STACK_SIZE
  #define DSA_MAX_STACK_SIZE (40*1024)
#endif

//optional: an implementation which can prepare a key once (expand the matrix, transform the key
//vectors) defines DSA_PREPARED_KEYS and the functions dsa_sk_prepare, dsa_pk_prepare,
//dsa_sign_prepared and dsa_verify_prepared (see "Prepared keys" in EXTERNAL_LIBRARIES.md)
#ifndef DSA_PREPARED_KEYS
  #define DSA_PREPARED_KEYS 0
#endif


typedef struct generic_mldsa_test_vectors_struct {
  const char* name;
	unsigned int mldsa_pset;
	const uint8_t*mldsa_seed;
	const uint8_t*sk;
	const uint8_t*pk;
	unsigned int nmessages;
	unsigned int message_size;
  const uint8_t *sign_messages;
	const uint8_t*sigs_sha256_digest;
} generic_mldsa_test_vectors_t;

#define GENERIC_TV(src) {\
  .name = src->name,\
  .mldsa_pset = src->mldsa_pset,\
  .mldsa_seed = src->mldsa_seed,\
	.sk = src->sk,\
	.pk = src->pk,\
	.nmessages = src->nmessages,\
	.message_size = src->message_size,\
	.sign_messages = (const uint8_t *)&(src->sign_messages),\
	.sigs_sha256_digest = src->sigs_sha256_digest\
}

const generic_mldsa_test_vectors_t *generic_tv;
uint8_t private_key[DSA_PRIVATE_KEY_SIZE]={0};
uint8_t public_key[DSA_PUBLIC_KEY_SIZE]={0};
uint8_t signature[DSA_SIG_SIZE]={0};
#if DSA_PREPARED_KEYS
//signature made with the prepared private key, must equal the one in signature
uint8_t signature_prepared[DSA_SIG_SIZE]={0};
#endif
static size_t message_size;
void set_gpo0(unsigned int);

typedef void(*dsa_sign_t)(const void*const private_key,
  void* signature,
  const void*const message,
  size_t message_size);

#if PSET == 44
  #include "mldsa44-m69-hBFB024F2.c" 
  static const mldsa44_m69_test_vectors_t*tv = &mldsa44_m69_test_vectors;
  #include "mldsa44-m10K-h6AA1568B.c" 
  static const mldsa44_m10K_test_vectors_t*tv10K = &mldsa44_m10K_test_vectors;
  #include "mldsa44-m1M-h19FDA9AA.c" 
  static const mldsa44_m1M_test_vectors_t*tv1M = &mldsa44_m1M_test_vectors;
#endif

#if PSET == 65
  #include "mldsa65-m69-hE1970117.c"
  static const mldsa65_m69_test_vectors_t*tv = &mldsa65_m69_test_vectors;
  #include "mldsa65-m10K-h5DD83C7E.c" 
  static const mldsa65_m10K_test_vectors_t*tv10K = &mldsa65_m10K_test_vectors;
  #include "mldsa65-m1M-hDA428ED5.c" 
  static const mldsa65_m1M_test_vectors_t*tv1M = &mldsa65_m1M_test_vectors;
#endif

#if PSET == 87
  #include "mldsa87-m69-hF0AA0CAA.c"
  static const mldsa87_m69_test_vectors_t*tv = &mldsa87_m69_test_vectors;
  #include "mldsa87-m10K-hECF6652D.c" 
  static const mldsa87_m10K_test_vectors_t*tv10K = &mldsa87_m10K_test_vectors;
  #include "mldsa87-m1M-h89D1B828.c" 
  static const mldsa87_m1M_test_vectors_t*tv1M = &mldsa87_m1M_test_vectors;
#endif

//With the build option QUICK=1, a fixed subset, 1 trial each, to track a slow platform (an RTL model): three of the
//69-byte messages, chosen by the attempts their signatures take (the set's record <name>.sel.py, repetitions): one
//signed at the first attempt, the first that takes the median number of attempts, and the slowest; no 10 KB or 1 MB
//message. The digest of the signatures covers every message of the set, so it is not checked: each signature is
//checked by its verification only. The results carry "subset" "quick": format_results.py leaves them out unless
//asked (--quick), so they never enter a round.
#ifndef QUICK
  #define QUICK 0
#endif
#define DSA_NTRIALS (QUICK ? 1 : 5)
#if QUICK
  #if PSET == 44
    static const unsigned int quick_messages[] = {1, 28, 0}; //1, 3 (the median) and 96 attempts
  #elif PSET == 65
    static const unsigned int quick_messages[] = {1, 0}; //1 (also the median) and 116 attempts
  #elif PSET == 87
    static const unsigned int quick_messages[] = {1, 30, 0}; //1, 3 (the median) and 85 attempts
  #endif
#endif

static const uint8_t*tv_sign_message;
#ifndef MSG_MAX_SIZE
  #if LARGE_TV
    #define MSG_MAX_SIZE (1*1024*1024)
  #else
    #define MSG_MAX_SIZE (10*1024)
#endif
#endif 
static uint8_t message[MSG_MAX_SIZE] = {0};
static void mldsa_gen_key_args(uintptr_t*args){
  args[0] = (uintptr_t)generic_tv->mldsa_seed;
}
static void mldsa_sign_args(uintptr_t*args){
  args[0] = (uintptr_t)signature;
  args[1] = (uintptr_t)message;
  args[2] = generic_tv->message_size;
  message_size = generic_tv->message_size;
  memset(message,0,generic_tv->message_size);
  memcpy(message,tv_sign_message,8);
}
#if DSA_PREPARED_KEYS
static void mldsa_prepare_args(uintptr_t*args){
  args[0] = 0; //unused: LBMK_benchmarkit needs one argument at least
}
static void mldsa_sign_prepared_args(uintptr_t*args){
  mldsa_sign_args(args);
  args[0] = (uintptr_t)signature_prepared;
}
#endif
static void mldsa_verify_args(uintptr_t*args){
  args[0] = (uintptr_t)signature;
  args[1] = (uintptr_t)message;
  args[2] = generic_tv->message_size;
  message_size = generic_tv->message_size;
  memset(message,0,generic_tv->message_size);
  memcpy(message,tv_sign_message,8);
}

uint64_t mldsa_gen_key_dut(uintptr_t*args){
  //anything here is part of the benchmark, so it should be just setting arguments
  uintptr_t*argsp = (uintptr_t*)args;
  const void*const seed=(const void*const)argsp[0];
  dsa_gen_key_from_seed(PSET,seed);
  return 0;
} 
void mldsa_gen_key_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  dsa_get_public_key(public_key);
  if(memcmp(public_key,generic_tv->pk, sizeof public_key)){
    throw_exception(ERROR_SANITY_CHECK | ERROR_PUBLIC_KEY);
  }
  dsa_get_private_key(private_key);
  if(memcmp(private_key,generic_tv->sk, sizeof private_key)){
    throw_exception(ERROR_SANITY_CHECK | ERROR_PRIVATE_KEY);
  }
}
uint64_t mldsa_sign_dut(uintptr_t*args){
  //anything here is part of the benchmark, so it should be just setting arguments
  uintptr_t*argsp = (uintptr_t*)args;
  void* signature=(void*)argsp[0];
  const void*const message=(const void*const)argsp[1];
  size_t message_size=argsp[2];
  dsa_sign(PSET,signature,message,message_size);
  return 0;
} 
void mldsa_sign_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  //LBMK_println_bytes("\n\r\nmsg: ",message, 8);
  //LBMK_println_bytes("\n\r\nsig: ",signature, 16);
  //LBMK_println_bytes("\n\r\npub: ",public_key, 16);
  if(dsa_verify(PSET,signature,message,message_size)){
    throw_exception(ERROR_VERIFY);
  }
}
uint64_t mldsa_verify_dut(uintptr_t*args){
  //anything here is part of the benchmark, so it should be just setting arguments
  uintptr_t*argsp = (uintptr_t*)args;
  //const void*const public_key=(const void*const)argsp[0];
  void* signature=(void*)argsp[0];
  const void*const message=(const void*const)argsp[1];
  size_t message_size=argsp[2];
  return dsa_verify(PSET,signature,message,message_size);
} 
void mldsa_verify_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  //check if verify was succesful, we benchmark only succesful case
  if(output){
    throw_exception(ERROR_VERIFY);
  }
}

#if DSA_PREPARED_KEYS
uint64_t mldsa_sk_prepare_dut(uintptr_t*args){
  dsa_sk_prepare(PSET);
  return 0;
}
uint64_t mldsa_pk_prepare_dut(uintptr_t*args){
  dsa_pk_prepare(PSET);
  return 0;
}
uint64_t mldsa_sign_prepared_dut(uintptr_t*args){
  //anything here is part of the benchmark, so it should be just setting arguments
  uintptr_t*argsp = (uintptr_t*)args;
  void* signature=(void*)argsp[0];
  const void*const message=(const void*const)argsp[1];
  size_t message_size=argsp[2];
  dsa_sign_prepared(PSET,signature,message,message_size);
  return 0;
}
void mldsa_sign_prepared_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  //signing is deterministic: the prepared key must give the signature of the plain one
  if(memcmp(signature_prepared,signature,sizeof signature)){
    throw_exception(ERROR_SIGN | ERROR_PREPARED);
  }
}
uint64_t mldsa_verify_prepared_dut(uintptr_t*args){
  //anything here is part of the benchmark, so it should be just setting arguments
  uintptr_t*argsp = (uintptr_t*)args;
  void* signature=(void*)argsp[0];
  const void*const message=(const void*const)argsp[1];
  size_t message_size=argsp[2];
  return dsa_verify_prepared(PSET,signature,message,message_size);
}
void mldsa_verify_prepared_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  //we benchmark only the succesful case
  if(output){
    throw_exception(ERROR_VERIFY | ERROR_PREPARED);
  }
}
#endif

benchmark_setup_t mldsa_gen_key_benchmark_setup = {
  .dut_name = "mldsa_gen_key",
  .dut = mldsa_gen_key_dut,
  .args_setup_name = "mldsa_gen_key",
  .args_setup = mldsa_gen_key_args,
  .nargs = 1,
  .ntrials = DSA_NTRIALS,
  .max_stack_size = DSA_MAX_STACK_SIZE,
  .post_exec = mldsa_gen_key_post_exec,
  .nextra_data = 0
};
benchmark_setup_t mldsa_sign_benchmark_setup = {
  .dut_name = "mldsa_sign",
  .dut = mldsa_sign_dut,
  .args_setup_name = "mldsa_sign",
  .args_setup = mldsa_sign_args,
  .nargs = 3,
  .ntrials = DSA_NTRIALS,
  .max_stack_size = DSA_MAX_STACK_SIZE,
  .post_exec = mldsa_sign_post_exec,
  .nextra_data = 0
};
benchmark_setup_t mldsa_verify_benchmark_setup = {
  .dut_name = "mldsa_verify",
  .dut = mldsa_verify_dut,
  .args_setup_name = "mldsa_verify",
  .args_setup = mldsa_verify_args,
  .nargs = 3,
  .ntrials = DSA_NTRIALS,
  .max_stack_size = DSA_MAX_STACK_SIZE,
  .post_exec = mldsa_verify_post_exec,
  .nextra_data = 0
};

#if DSA_PREPARED_KEYS
benchmark_setup_t mldsa_sk_prepare_benchmark_setup = {
  .dut_name = "mldsa_sk_prepare",
  .dut = mldsa_sk_prepare_dut,
  .args_setup_name = "mldsa_sk_prepare",
  .args_setup = mldsa_prepare_args,
  .nargs = 1,
  .ntrials = DSA_NTRIALS,
  .max_stack_size = DSA_MAX_STACK_SIZE,
  .post_exec = 0,
  .nextra_data = 0
};
benchmark_setup_t mldsa_pk_prepare_benchmark_setup = {
  .dut_name = "mldsa_pk_prepare",
  .dut = mldsa_pk_prepare_dut,
  .args_setup_name = "mldsa_pk_prepare",
  .args_setup = mldsa_prepare_args,
  .nargs = 1,
  .ntrials = DSA_NTRIALS,
  .max_stack_size = DSA_MAX_STACK_SIZE,
  .post_exec = 0,
  .nextra_data = 0
};
benchmark_setup_t mldsa_sign_prepared_benchmark_setup = {
  .dut_name = "mldsa_sign_prepared",
  .dut = mldsa_sign_prepared_dut,
  .args_setup_name = "mldsa_sign_prepared",
  .args_setup = mldsa_sign_prepared_args,
  .nargs = 3,
  .ntrials = DSA_NTRIALS,
  .max_stack_size = DSA_MAX_STACK_SIZE,
  .post_exec = mldsa_sign_prepared_post_exec,
  .nextra_data = 0
};
benchmark_setup_t mldsa_verify_prepared_benchmark_setup = {
  .dut_name = "mldsa_verify_prepared",
  .dut = mldsa_verify_prepared_dut,
  .args_setup_name = "mldsa_verify_prepared",
  .args_setup = mldsa_verify_args,
  .nargs = 3,
  .ntrials = DSA_NTRIALS,
  .max_stack_size = DSA_MAX_STACK_SIZE,
  .post_exec = mldsa_verify_prepared_post_exec,
  .nextra_data = 0
};
#endif

#include "sha-256.h"
uint8_t sigs_digest[32];

void benchmarkit(benchmark_setup_t*sign, benchmark_setup_t*verify, const generic_mldsa_test_vectors_t *tv){
  generic_tv = tv;
  LBMK_benchmarkit(&mldsa_gen_key_benchmark_setup,0);
#if DSA_PREPARED_KEYS
  //from the key pair just generated
  LBMK_benchmarkit(&mldsa_sk_prepare_benchmark_setup,0);
  LBMK_benchmarkit(&mldsa_pk_prepare_benchmark_setup,0);
#endif

  memset(sigs_digest,0,sizeof sigs_digest);
  struct Sha_256 sha_256;
  sha_256_init(&sha_256, sigs_digest);

#if QUICK
  for(unsigned int q = 0;q < NELEM(quick_messages); q++){
    const unsigned int index = quick_messages[q];
    if(index >= tv->nmessages){
      throw_exception(ERROR_MISC | __LINE__);
    }
#else
  for(unsigned int index = 0;index < tv->nmessages; index++){
#endif
    tv_sign_message = (const uint8_t*)&(tv->sign_messages[index*8]);
    LBMK_benchmarkit(sign,index);
    LBMK_benchmarkit(verify,index);
#if DSA_PREPARED_KEYS
    LBMK_benchmarkit(&mldsa_sign_prepared_benchmark_setup,index);
    LBMK_benchmarkit(&mldsa_verify_prepared_benchmark_setup,index);
#endif
    //LBMK_println_bytes("\n\r\nmsg: ",tv_sign_message, 8);
    //LBMK_println_bytes("\n\r\nsig: ",signature, 16);
    sha_256_write(&sha_256, signature, sizeof signature);
  }

  //sanity check
  sha_256_close(&sha_256);
  if(!QUICK && memcmp(sigs_digest,tv->sigs_sha256_digest, sizeof sigs_digest)){
    throw_exception(ERROR_MISC | __LINE__);
  }
}

void lean_benchmark(unsigned int ninfo, const char*info[], bool run_forever){
  const char*sw_build_info[] = {
    "sw_target_cpu", xstr(CPU),
    "algo", "mldsa",
    "pset", xstr(PSET),
    "impl_name", IMPL_NAME,
    LBMK_BUILD_INFO,
    "sw_version", xstr(GIT_VERSION),
    "tv_name", tv->name,
#if QUICK
    "subset", "quick",
#endif
  };
  const unsigned int n_all_info = ninfo+NELEM(sw_build_info);
  const char*all_info[n_all_info];
  for(unsigned int i=0;i<ninfo;i++){
    all_info[i] = info[i];
  }
  for(unsigned int i=0;i<NELEM(sw_build_info);i++){
    all_info[ninfo+i] = sw_build_info[i];
  }
  uint32_t err_code=-1;
  if(0 == (err_code = setjmp(*exception_ctx))){
    while(1){
      LBMK_announce_start(NELEM(all_info),all_info);

      const bool msg69=1;
      const bool msg10K=!QUICK && (MSG_MAX_SIZE) >= 10*1024;
      const bool msg1M=!QUICK && (MSG_MAX_SIZE) >= 1*1024*1024;
      benchmark_setup_t*sign = &mldsa_sign_benchmark_setup;
      benchmark_setup_t*verify = &mldsa_verify_benchmark_setup;
      if(msg69){
        generic_mldsa_test_vectors_t generic_tv = GENERIC_TV(tv);
        sign->args_setup_name = "mldsa_sign69";
        verify->args_setup_name = "mldsa_verify69";
#if DSA_PREPARED_KEYS
        mldsa_sign_prepared_benchmark_setup.args_setup_name = "mldsa_sign_prepared69";
        mldsa_verify_prepared_benchmark_setup.args_setup_name = "mldsa_verify_prepared69";
#endif
        benchmarkit(sign,verify,&generic_tv);
      }
      if(msg10K){
        generic_mldsa_test_vectors_t generic_tv = GENERIC_TV(tv10K);
        sign->args_setup_name = "mldsa_sign10K";
        verify->args_setup_name = "mldsa_verify10K";
#if DSA_PREPARED_KEYS
        mldsa_sign_prepared_benchmark_setup.args_setup_name = "mldsa_sign_prepared10K";
        mldsa_verify_prepared_benchmark_setup.args_setup_name = "mldsa_verify_prepared10K";
#endif
        benchmarkit(sign,verify,&generic_tv);
      }
      if(msg1M){
        generic_mldsa_test_vectors_t generic_tv = GENERIC_TV(tv1M);
        sign->args_setup_name = "mldsa_sign1M";
        verify->args_setup_name = "mldsa_verify1M";
#if DSA_PREPARED_KEYS
        mldsa_sign_prepared_benchmark_setup.args_setup_name = "mldsa_sign_prepared1M";
        mldsa_verify_prepared_benchmark_setup.args_setup_name = "mldsa_verify_prepared1M";
#endif
        benchmarkit(sign,verify,&generic_tv);
      }

      LBMK_announce_end();
      if(!run_forever) break;
    }
  }else{
    {
      const char*msg = "\n\r\nEXCEPTION ";
      LBMK_com_tx(msg,strlen(msg));
    }
    tx_u32_str(err_code);
    {
      const char*msg = "\n\r\n";
      LBMK_com_tx(msg,strlen(msg));
    }
  }
}
