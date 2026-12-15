	.attribute	4, 16
	.attribute	5, "rv32i2p1_m2p0_c2p0_zmmul1p0_zca1p0"
	.file	"classify.c"
	.text
	.globl	classify                        # -- Begin function classify
	.p2align	1
	.type	classify,@function
classify:                               # @classify
# %bb.0:
	li	a4, 27
	mul	a1, a1, a4
	li	a4, 75
	mul	a3, a3, a4
	slli	a4, a0, 6
	slli	a5, a2, 7
	add	a0, a0, a4
	sub	a5, a5, a2
	add	a0, a0, a5
	add	a0, a0, a1
	add	a0, a0, a3
	addi	a0, a0, -161
	ret
.Lfunc_end0:
	.size	classify, .Lfunc_end0-classify
                                        # -- End function
	.ident	"Homebrew clang version 23.1.7"
	.section	".note.GNU-stack","",@progbits
	.addrsig
