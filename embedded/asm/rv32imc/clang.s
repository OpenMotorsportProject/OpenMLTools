	.attribute	4, 16
	.attribute	5, "rv32i2p1_m2p0_c2p0_zmmul1p0_zca1p0"
	.file	"classify.c"
	.text
	.globl	classify                        # -- Begin function classify
	.p2align	1
	.type	classify,@function
classify:                               # @classify
# %bb.0:
	slli	a2, a0, 1
	add	a0, a0, a2
	slli	a1, a1, 1
	sub	a0, a0, a1
	sltiu	a0, a0, 638
	ret
.Lfunc_end0:
	.size	classify, .Lfunc_end0-classify
                                        # -- End function
	.ident	"Homebrew clang version 23.1.7"
	.section	".note.GNU-stack","",@progbits
	.addrsig
