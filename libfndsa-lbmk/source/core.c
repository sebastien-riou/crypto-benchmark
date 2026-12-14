// With FNDSA_EXTERNAL (CRYPTO_LIB of an external library with fndsa.cmake, e.g. FABLE): fndsa_verify() of the
// external library's fndsa.h on the same vector, without the steps; or with PSET=1024, FN-DSA-1024 on
// fndsa1024_kat.h (the firmware verifies FN-DSA-512 only).
// FN-DSA-512 verify of pqs-fw-fortress-rot (fw/crypto/fndsa): the firmware's backend, pqs_fndsa_backend_verify(),
// on the firmware's known-answer vector (tests/fndsa_verify_test/host/fndsa_kat.h), plus its three steps alone.
// The library (libfndsa-fortress.a, ../fndsa-fortress) is the firmware's verify set with the firmware's defines;
// SHAKE256 is the vendored Falcon's own shake.c behind tools/fndsa_kat/host_pqs_hash.c.
#include <setjmp.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "lbmk.h"
#ifndef PSET
#define PSET 512
#endif
#if PSET == 1024
#ifndef FNDSA_EXTERNAL
#error "FN-DSA-1024: an external library only (the firmware verifies FN-DSA-512)"
#endif
#include "fndsa1024_kat.h"
#elif PSET == 512
#include "fndsa_kat.h"
#else
#error "PSET: 512 or 1024"
#endif
#ifdef FNDSA_EXTERNAL
// an external library with the API of mlkem-fable5.2's fndsa.h: fndsa_verify() alone, on the same vector
#include "fndsa.h"
#define PQS_FNDSA_BACKEND_OK 0u
#define PQS_FNDSA_BACKEND_VERIFY_FAILED ((uint32_t)-1)
#else
#include "pqs_algo.h"
#include "pqs_fndsa_backend.h"
#include "inner.h"
#endif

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

#define ERROR_SANITY_CHECK  0x50000000

#define xstr(s) str(s)
#define str(s) #s
#define NELEM(x) (sizeof((x)) / sizeof((x)[0]))

#ifdef FNDSA_EXTERNAL
#define IMPL_NAME "external-fndsa-verify"
#else
#define IMPL_NAME "fortress-fndsa-verify"
#endif

#if PSET == 1024
#define LOGN 10u
#define PK_LEN 1793u
#define SIG_LEN 1280u
#define TV_NAME "fable-fndsa1024-vec30"
#else
#define LOGN 9u
#define PK_LEN 897u
#define SIG_LEN 666u
#define TV_NAME "fortress-fndsa-kat"
#endif
#define N (1u << LOGN)
#define NONCE_LEN 40u
#define SIG_BODY_OFF (1u + NONCE_LEN)

static uint8_t sig_bad[SIG_LEN];
static volatile uint32_t last_result;
#ifndef FNDSA_EXTERNAL
// the backend's workspace: a context slot of the firmware (8-byte aligned)
static uint64_t ctx_buf[(PQS_FNDSA_CTX_SIZE + 7) / 8];

// the steps alone, in the backend's order (pqs_fndsa_backend.c)
static inner_shake256_context step_hash;
static uint16_t step_h[N];
static uint16_t step_c0[N];
static int16_t step_s2[N];
static uint16_t step_tmp[N];
#endif

static void verify_args(uintptr_t*args){
  args[0] = (uintptr_t)fndsa_kat_sig;
  args[1] = PQS_FNDSA_BACKEND_OK;
}
static void verify_reject_args(uintptr_t*args){
  memcpy(sig_bad, fndsa_kat_sig, SIG_LEN);
  sig_bad[1] ^= 0x01;  // one bit of the nonce: decodes, hashes to another c0, fails the norm check
  args[0] = (uintptr_t)sig_bad;
  args[1] = PQS_FNDSA_BACKEND_VERIFY_FAILED;
}
static uint64_t verify_dut(uintptr_t*args){
#ifdef FNDSA_EXTERNAL
  last_result = (uint32_t)fndsa_verify((const uint8_t*)args[0], SIG_LEN, fndsa_kat_msg, sizeof(fndsa_kat_msg),
                                       fndsa_kat_pk);
#else
  last_result = pqs_fndsa_backend_verify(ctx_buf, sizeof(ctx_buf), PQS_FNDSA_512, fndsa_kat_pk,
                                         (const uint8_t*)args[0], SIG_LEN, fndsa_kat_msg, sizeof(fndsa_kat_msg),
                                         NULL, 0);
#endif
  return 0;
}
static void verify_post(tlv_t*extra, uintptr_t*args, uint64_t output){
  (void)extra; (void)output;
  if(last_result != args[1]) throw_exception(ERROR_SANITY_CHECK | 1);
}

#ifndef FNDSA_EXTERNAL
static void decode_args(uintptr_t*args){ (void)args; }
static uint64_t decode_dut(uintptr_t*args){
  (void)args;
  size_t a = Zf(modq_decode)(step_h, LOGN, fndsa_kat_pk + 1, PK_LEN - 1);
  size_t b = Zf(comp_decode)(step_s2, LOGN, fndsa_kat_sig + SIG_BODY_OFF, SIG_LEN - SIG_BODY_OFF);
  last_result = (a == PK_LEN - 1) && b != 0;
  return 0;
}
static void step_post(tlv_t*extra, uintptr_t*args, uint64_t output){
  (void)extra; (void)args; (void)output;
  if(last_result != 1) throw_exception(ERROR_SANITY_CHECK | 2);
}

static uint64_t hash_dut(uintptr_t*args){
  (void)args;
  inner_shake256_init(&step_hash);
  inner_shake256_inject(&step_hash, fndsa_kat_sig + 1, NONCE_LEN);
  inner_shake256_inject(&step_hash, fndsa_kat_msg, sizeof(fndsa_kat_msg));
  inner_shake256_flip(&step_hash);
  Zf(hash_to_point_vartime)(&step_hash, step_c0, LOGN);
  last_result = !pqs_fndsa_shake256_failed(&step_hash);
  pqs_fndsa_shake256_release(&step_hash);
  return 0;
}

// h decoded again before each trial: to_ntt_monty() transforms it in place
static void ntt_args(uintptr_t*args){
  (void)args;
  Zf(modq_decode)(step_h, LOGN, fndsa_kat_pk + 1, PK_LEN - 1);
}
static uint64_t ntt_dut(uintptr_t*args){
  (void)args;
  Zf(to_ntt_monty)(step_h, LOGN);
  last_result = Zf(verify_raw)(step_c0, step_s2, step_h, LOGN, (uint8_t*)step_tmp);
  return 0;
}
#endif

#if defined(QUICK) && QUICK
#define NTRIALS 1
#else
#define NTRIALS 5
#endif
#define SETUP(dut_, args_, name_, post_) { .dut_name = dut_, .dut = name_##_dut, .args_setup_name = args_, \
  .args_setup = name_##_args, .nargs = 2, .ntrials = NTRIALS, .max_stack_size = 16*1024, .post_exec = post_, \
  .nextra_data = 0 }
#define verify_reject_dut verify_dut
#define hash_args decode_args
static benchmark_setup_t setups[] = {
  SETUP("fndsa_verify", "fndsa_verify", verify, verify_post),
  SETUP("fndsa_verify", "fndsa_verify_reject", verify_reject, verify_post),
#ifndef FNDSA_EXTERNAL  // the steps: the firmware's functions
  SETUP("fndsa_decode", "fndsa_decode", decode, step_post),
  SETUP("fndsa_hash_to_point", "fndsa_hash_to_point", hash, step_post),
  SETUP("fndsa_ntt_verify", "fndsa_ntt_verify", ntt, step_post),
#endif
};

void lean_benchmark(unsigned int ninfo, const char*info[], bool run_forever){
  const char*sw_build_info[] = {
    "sw_target_cpu", xstr(CPU),
    "algo", "fndsa",
    "pset", xstr(PSET),
    "impl_name", IMPL_NAME,
    LBMK_BUILD_INFO,
    "sw_version", xstr(GIT_VERSION),
    "tv_name", TV_NAME,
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
      for(unsigned int i=0;i<NELEM(setups);i++){
        LBMK_benchmarkit(&setups[i],0);
      }
      LBMK_announce_end();
      if(!run_forever) break;
    }
    LBMK_println("done");
  }else{
    LBMK_println("");
    LBMK_println("EXCEPTION");
    LBMK_println32x("Error code: 0x",err_code);
    LBMK_println32x("Result: 0x",last_result);
  }
}
