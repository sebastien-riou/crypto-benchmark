# The host's native code: the target "native" of lean-bsp-linux-host, which builds with the host compiler and no
# CPU flag (its cflags are empty), so neither does crypto-benchmark: a library that wants an instruction set
# (AVX2, AVX-512) selects it in its own build. lean-benchmark and the other per-target libraries are those of
# target/linux (link_ext.py).
set(cpu_PARAMS ${cpu_PARAMS}
)
