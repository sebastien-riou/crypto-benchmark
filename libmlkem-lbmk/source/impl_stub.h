#pragma once

#define IMPL_NAME "stub"
#include <lean-benchmark/lean-benchmark.h>

static void kem_init(void){
}

static void kem_keygen(
  const void*const seed,
  void*public_key,
  void*secret_key
){
  LBMK_touch_pointers(3, seed, public_key, secret_key);
}

static void kem_encaps(
  const void*const public_key,
  const void*const seed,
  void*ciphertext,
  void*shared_secret
){
  LBMK_touch_pointers(4, public_key, seed, ciphertext, shared_secret);
}

static void kem_decaps(
  const void*const secret_key,
  const void*const ciphertext,
  void*shared_secret
){
  LBMK_touch_pointers(3, secret_key, ciphertext, shared_secret);
}

#if KEM_STREAM
//the stream harness (core_stream.h): the same calls, without a library, for the footprint
#define KEM_HAS_STREAM 1
static void kem_encaps_stream(const void*const public_key, const void*const seed, kem_stream*out, void*shared_secret){
  LBMK_touch_pointers(4, public_key, seed, out, shared_secret);
}
static void kem_decaps_stream(const void*const secret_key, kem_stream*in, void*shared_secret){
  LBMK_touch_pointers(3, secret_key, in, shared_secret);
}
#endif
