	.attribute	4, 16
	.attribute	5, "rv32i2p1_m2p0_c2p0_zmmul1p0_zca1p0"
	.file	"classify.f6d2076ffa9d329-cgu.0"
	.section	.text.classify,"ax",@progbits
	.globl	classify
	.p2align	1
	.type	classify,@function
classify:
	slli	a2, a0, 1
	add	a0, a0, a2
	slli	a1, a1, 1
	sub	a0, a0, a1
	sltiu	a0, a0, 638
	ret
.Lfunc_end0:
	.size	classify, .Lfunc_end0-classify

	.ident	"rustc version 1.95.0 (59807616e 2026-04-14)"
	.section	".note.GNU-stack","",@progbits
