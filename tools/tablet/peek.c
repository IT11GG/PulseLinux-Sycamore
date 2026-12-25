// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * peek ADDR [COUNT]: print COUNT (default 1) 32-bit words read through
 * /dev/mem from physical address ADDR. Freestanding static aarch64 binary
 * (no libc) for the bring-up rootfs. Read-only. Invoked as "memdump ADDR
 * LEN" (a link to the same binary) it writes LEN bytes of physical memory
 * to stdout instead, e.g. the scanout buffer for a screenshot. Invoked as
 * "poke ADDR VALUE" it writes one 32-bit register and prints the read-back.
 *
 * Build (clang; GCC ignores the naked attribute on arm64):
 *   clang --target=aarch64-linux-gnu -static -nostdlib -ffreestanding \
 *         -fno-stack-protector -fuse-ld=lld -O2 -o peek peek.c
 * and link poke and memdump to it (the bring-up tools expect /root/peek
 * and /root/poke).
 */
typedef unsigned long u64;
typedef unsigned int u32;

static long sys(long n, long a, long b, long c, long d, long e, long f)
{
	register long x8 __asm__("x8") = n;
	register long x0 __asm__("x0") = a, x1 __asm__("x1") = b,
		      x2 __asm__("x2") = c, x3 __asm__("x3") = d,
		      x4 __asm__("x4") = e, x5 __asm__("x5") = f;
	__asm__ volatile("svc 0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2),
			 "r"(x3), "r"(x4), "r"(x5) : "memory");
	return x0;
}

static void out(const char *s, long n) { sys(64, 1, (long)s, n, 0, 0, 0); }

static u64 parse(const char *s)
{
	u64 v = 0;
	int base = 10;

	if (s[0] == '0' && (s[1] == 'x' || s[1] == 'X')) {
		base = 16;
		s += 2;
	}
	for (; *s; s++) {
		int d = *s >= 'a' ? *s - 'a' + 10 : *s >= 'A' ? *s - 'A' + 10 : *s - '0';
		v = v * base + d;
	}
	return v;
}

static void hex(char *p, u64 v, int n)
{
	while (n--) {
		p[n] = "0123456789abcdef"[v & 15];
		v >>= 4;
	}
}

static int memdump(int argc, char **argv)
{
	u64 addr, len, done = 0;
	long fd, r;
	char *m;

	if (argc < 3) {
		out("usage: memdump ADDR LEN\n", 24);
		return 1;
	}
	addr = parse(argv[1]);
	len = parse(argv[2]);
	if (addr & 0xfff) {
		out("ADDR must be page aligned\n", 26);
		return 1;
	}
	fd = sys(56, -100, (long)"/dev/mem", 0x101000 /* O_RDONLY|O_SYNC */, 0, 0, 0);
	if (fd < 0)
		return 1;
	m = (char *)sys(222, 0, (len + 0xfff) & ~0xfffUL, 1, 1, fd, addr);
	if ((long)m < 0 && (long)m > -4096)
		return 1;
	while (done < len) {
		r = sys(64, 1, (long)(m + done), len - done, 0, 0, 0);
		if (r <= 0)
			return 1;
		done += r;
	}
	return 0;
}

static int poke(int argc, char **argv)
{
	u64 addr, page;
	u32 val;
	long fd;
	volatile u32 *m;
	char line[32];

	if (argc < 3) {
		out("usage: poke ADDR VALUE\n", 23);
		return 1;
	}
	addr = parse(argv[1]) & ~3UL;
	val = parse(argv[2]);
	fd = sys(56, -100, (long)"/dev/mem", 0x101002 /* O_RDWR|O_SYNC */, 0, 0, 0);
	if (fd < 0)
		return 1;
	page = addr & ~0xfffUL;
	m = (volatile u32 *)sys(222, 0, 0x1000, 3 /* PROT_READ|PROT_WRITE */, 1, fd, page);
	if ((long)m < 0 && (long)m > -4096)
		return 1;
	m[(addr - page) / 4] = val;
	hex(line, addr, 8);
	line[8] = ':';
	line[9] = ' ';
	hex(line + 10, m[(addr - page) / 4], 8);
	line[18] = '\n';
	out(line, 19);
	return 0;
}

static int main2(int argc, char **argv)
{
	u64 addr, count = 1, page, off, len, i;
	long fd;
	volatile u32 *m;
	char line[32];

	{
		const char *p = argv[0], *b = p;

		for (; *p; p++)
			if (*p == '/')
				b = p + 1;
		if (b[0] == 'm' && b[1] == 'e' && b[2] == 'm')
			return memdump(argc, argv);
		if (b[0] == 'p' && b[1] == 'o' && b[2] == 'k')
			return poke(argc, argv);
	}
	if (argc < 2) {
		out("usage: peek ADDR [COUNT]\n", 25);
		return 1;
	}
	addr = parse(argv[1]) & ~3UL;
	if (argc > 2)
		count = parse(argv[2]);
	fd = sys(56, -100, (long)"/dev/mem", 0x101002 /* O_RDWR|O_SYNC */, 0, 0, 0);
	if (fd < 0) {
		out("open /dev/mem failed\n", 21);
		return 1;
	}
	page = addr & ~0xfffUL;
	off = addr - page;
	len = (off + count * 4 + 0xfff) & ~0xfffUL;
	m = (volatile u32 *)sys(222, 0, len, 1 /* PROT_READ */, 1 /* MAP_SHARED */, fd, page);
	if ((long)m < 0 && (long)m > -4096) {
		out("mmap failed\n", 12);
		return 1;
	}
	for (i = 0; i < count; i++) {
		hex(line, addr + i * 4, 8);
		line[8] = ':';
		line[9] = ' ';
		hex(line + 10, m[off / 4 + i], 8);
		line[18] = '\n';
		out(line, 19);
	}
	return 0;
}

__attribute__((naked)) void _start(void)
{
	__asm__("mov x0, sp\n"
		"ldr x1, [x0]\n"
		"add x2, x0, #8\n"
		"mov x0, x1\n"
		"mov x1, x2\n"
		"bl entry\n");
}

void entry(int argc, char **argv)
{
	sys(93, main2(argc, argv), 0, 0, 0, 0, 0);
}
