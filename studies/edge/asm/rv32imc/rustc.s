	.attribute	4, 16
	.attribute	5, "rv32i2p1_m2p0_c2p0_zmmul1p0_zca1p0"
	.file	"classify.f6d2076ffa9d329-cgu.0"
	.section	.text.classify,"ax",@progbits
	.globl	classify
	.p2align	1
	.type	classify,@function
classify:
	slli	a4, a0, 6
	add	a0, a0, a4
	li	a4, 27
	mul	a1, a1, a4
	slli	a4, a2, 7
	sub	a4, a4, a2
	li	a2, 75
	mul	a2, a3, a2
	add	a0, a0, a1
	add	a2, a2, a4
	add	a0, a0, a2
	addi	a0, a0, -161
	ret
.Lfunc_end0:
	.size	classify, .Lfunc_end0-classify

	.ident	"rustc version 1.95.0 (59807616e 2026-04-14)"
	.section	".note.GNU-stack","",@progbits
