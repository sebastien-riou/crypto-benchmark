//The ML-KEM harness of a board whose RAM cannot hold the keys and a ciphertext (build option KEM_STREAM=1, e.g. the
//NUCLEO-L011K4: 2 KiB of RAM, an ML-KEM-768 ciphertext alone is 1,088 bytes). Included by core.c instead of the
//usual harness:
//- one test case (gen-stream-tv.py: a key of a BTVG-MLKEM average set), its decapsulation key and its ciphertext as
//  constants in flash, read in place: no key or ciphertext buffer in RAM;
//- the implementation passes the ciphertext through a callback (kem_encaps_stream, kem_decaps_stream of its
//  impl_*.h, struct kem_stream in core.c): encapsulation hands it out and the callback compares it with the flash
//  copy; decapsulation reads it and the callback copies it from the flash copy, with the test case's reject bit
//  flipped for the implicit rejection case, without branches: the same code runs for both decapsulations. Each
//  callback also checks that the bytes go through in order, each once;
//- the callbacks run inside the timed call: their cost is part of the figures;
//- no key generation (its outputs, the two keys, do not fit), and no check of the input checks of FIPS 203 (they need
//  a key changed in RAM): the tables have encapsulation and the two decapsulations.
#if !defined(KEM_HAS_STREAM)
  #error "KEM_STREAM=1 needs an implementation with kem_encaps_stream and kem_decaps_stream (impl_*.h)"
#endif
#if PSET == 768
  #include "mlkem768-n1-hC2330ADD.c"
#else
  #error "KEM_STREAM: test vectors for ML-KEM-768 only (gen-stream-tv.py)"
#endif
static const mlkem_test_vectors_t*tv = &kem_stream_test_vectors;

static const mlkem_test_case_t*tv_case;
static unsigned int tv_case_index;
static uint8_t bench_shared_secret[KEM_SHARED_SECRET_SIZE]={0};

//the state of a callback: where the ciphertext is, and what went wrong
typedef struct {
  kem_stream io; //first: the implementation passes &io back
  unsigned int pos; //bytes of the ciphertext already through
  uint8_t diff; //encapsulation: OR of the differences with the flash copy; any callback: 0xFF for too many bytes
  uint8_t flip_bit; //decapsulation: the mask of the reject bit in its byte for the implicit rejection case, else 0
  int32_t flip_pos; //decapsulation: the byte of the reject bit
} bench_stream_t;
static bench_stream_t bench_stream;

static int bench_ciphertext_out(kem_stream*io, uint8_t*data, size_t len){
  bench_stream_t*const s = (bench_stream_t*)io;
  if(len > KEM_CIPHERTEXT_SIZE - s->pos){
    s->diff = 0xFF;
    return 1;
  }
  for(size_t i=0;i<len;i++){
    s->diff |= data[i] ^ kem_stream_ct[s->pos + i];
  }
  s->pos += len;
  return 0;
}
static int bench_ciphertext_in(kem_stream*io, uint8_t*data, size_t len){
  bench_stream_t*const s = (bench_stream_t*)io;
  if(len > KEM_CIPHERTEXT_SIZE - s->pos){
    s->diff = 0xFF;
    return 1;
  }
  for(size_t i=0;i<len;i++){
    data[i] = kem_stream_ct[s->pos + i];
  }
  //the reject bit is XORed with flip_bit by the same instructions in every call and both cases (flip_bit is 0 when
  //valid), without branches: valid and rejected decapsulation run the same harness code. In a call whose piece holds
  //the byte, in is 1; otherwise flip_bit is masked to 0 and XORed into data[0].
  const int32_t before = s->flip_pos - (int32_t)s->pos; //>= 0 if the byte is not before this piece
  const int32_t after = before - (int32_t)len; //< 0 if the byte is not after it
  const uint32_t in = ((uint32_t)(~before & after)) >> 31;
  const uint32_t mask = 0u - in;
  data[(uint32_t)before & mask] ^= (uint8_t)(s->flip_bit & mask);
  s->pos += len;
  return 0;
}
static void bench_stream_reset(int (*fn)(kem_stream*, uint8_t*, size_t), uint8_t reject){
  bench_stream.io.fn = fn;
  bench_stream.pos = 0;
  bench_stream.diff = 0;
  bench_stream.flip_pos = (int32_t)(tv_case->reject_bit >> 3);
  bench_stream.flip_bit = reject ? (uint8_t)(1u << (tv_case->reject_bit & 7)) : 0;
  memset(bench_shared_secret,0,sizeof bench_shared_secret);
}
static void check_stream(uint32_t err_code){
  if(KEM_CIPHERTEXT_SIZE != bench_stream.pos || bench_stream.diff){
    throw_exception(ERROR_SANITY_CHECK | (tv_case_index << 8) | err_code);
  }
}
static void check_shared_secret(const uint8_t expected[KEM_SHARED_SECRET_SIZE], uint32_t err_code){
  if(memcmp(bench_shared_secret,expected,sizeof bench_shared_secret)){
    throw_exception(ERROR_SANITY_CHECK | (tv_case_index << 8) | err_code);
  }
}

static void bench_encaps_args(uintptr_t*args){
  bench_stream_reset(bench_ciphertext_out, 0);
  args[0] = (uintptr_t)(kem_stream_dk + KEM_DK_EK_OFFSET); //ek, in dk
  args[1] = (uintptr_t)tv_case->encaps_seed;
  args[2] = (uintptr_t)&bench_stream.io;
  args[3] = (uintptr_t)bench_shared_secret;
}
static uint64_t bench_encaps_dut(uintptr_t*args){
  //anything here is part of the benchmark, so it should be just setting arguments
  kem_encaps_stream((const void*)args[0], (const void*)args[1], (kem_stream*)args[2], (void*)args[3]);
  return 0;
}
static void bench_encaps_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  check_stream(ERROR_CIPHERTEXT);
  check_shared_secret(tv_case->ss, ERROR_SHARED_SECRET);
  kem_extra_data(extra_data_info);
}

static void bench_decaps_args_flip(uintptr_t*args, uint8_t reject){
  bench_stream_reset(bench_ciphertext_in, reject);
  args[0] = (uintptr_t)kem_stream_dk;
  args[1] = (uintptr_t)&bench_stream.io;
  args[2] = (uintptr_t)bench_shared_secret;
}
static void bench_decaps_args(uintptr_t*args){
  bench_decaps_args_flip(args, 0);
}
//the ciphertext with the bit reject_bit of the test case flipped: decapsulation shall not fail but output the
//implicit rejection shared secret J(z || c')
static void bench_decaps_reject_args(uintptr_t*args){
  bench_decaps_args_flip(args, 1);
}
static uint64_t bench_decaps_dut(uintptr_t*args){
  //anything here is part of the benchmark, so it should be just setting arguments
  kem_decaps_stream((const void*)args[0], (kem_stream*)args[1], (void*)args[2]);
  return 0;
}
static void bench_decaps_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  check_stream(ERROR_CIPHERTEXT);
  check_shared_secret(tv_case->ss, ERROR_SHARED_SECRET);
  kem_extra_data(extra_data_info);
}
static void bench_decaps_reject_post_exec(tlv_t*extra_data_info, uintptr_t*args,uint64_t output){
  check_stream(ERROR_CIPHERTEXT);
  check_shared_secret(tv_case->ss_reject, ERROR_REJECT);
  kem_extra_data(extra_data_info);
}

static benchmark_setup_t bench_encaps_setup = {
  .dut_name = "mlkem_encaps",
  .dut = bench_encaps_dut,
  .args_setup_name = "mlkem_encaps",
  .args_setup = bench_encaps_args,
  .nargs = 4,
  .ntrials = NTRIALS,
  .max_stack_size = KEM_MAX_STACK_SIZE,
  .post_exec = bench_encaps_post_exec,
  .nextra_data = KEM_NEXTRA_DATA
};
static benchmark_setup_t bench_decaps_setup = {
  .dut_name = "mlkem_decaps",
  .dut = bench_decaps_dut,
  .args_setup_name = "mlkem_decaps",
  .args_setup = bench_decaps_args,
  .nargs = 3,
  .ntrials = NTRIALS,
  .max_stack_size = KEM_MAX_STACK_SIZE,
  .post_exec = bench_decaps_post_exec,
  .nextra_data = KEM_NEXTRA_DATA
};
static benchmark_setup_t bench_decaps_reject_setup = {
  .dut_name = "mlkem_decaps",
  .dut = bench_decaps_dut,
  .args_setup_name = "mlkem_decaps_reject",
  .args_setup = bench_decaps_reject_args,
  .nargs = 3,
  .ntrials = NTRIALS,
  .max_stack_size = KEM_MAX_STACK_SIZE,
  .post_exec = bench_decaps_reject_post_exec,
  .nextra_data = KEM_NEXTRA_DATA
};

void lean_benchmark(unsigned int ninfo, const char*info[], bool run_forever){
  const char*sw_build_info[] = {
    "sw_target_cpu", xstr(CPU),
    "algo", "mlkem",
    "pset", xstr(PSET),
    "impl_name", IMPL_NAME,
    LBMK_BUILD_INFO,
    "sw_version", xstr(GIT_VERSION),
    "tv_name", tv->name,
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
    if(tv->mlkem_pset != PSET){
      throw_exception(ERROR_PSET);
    }
    kem_init();
    while(1){
      LBMK_announce_start(NELEM(all_info),all_info);
      for(tv_case_index=0;tv_case_index<tv->ncases;tv_case_index++){
        tv_case = &tv->cases[tv_case_index];
        if(tv_case->reject_bit >= 8*KEM_CIPHERTEXT_SIZE){
          throw_exception(ERROR_PSET | tv_case_index); //not a test case of this parameter set
        }
        LBMK_benchmarkit(&bench_encaps_setup,tv_case_index);
        LBMK_benchmarkit(&bench_decaps_setup,tv_case_index);
        LBMK_benchmarkit(&bench_decaps_reject_setup,tv_case_index);
      }
      LBMK_announce_end();
      if(!run_forever) break;
    }
    LBMK_println("done");
  }else{
    LBMK_println("");
    LBMK_println("EXCEPTION");
    LBMK_println32x("Error code: 0x",err_code);
  }
}
