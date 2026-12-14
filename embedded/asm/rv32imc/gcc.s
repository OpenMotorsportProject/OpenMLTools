	.file	"classify.c"
	.option nopic
	.option norelax
	.attribute arch, "rv32i2p1_m2p0_c2p0_zmmul1p0_zca1p0"
	.attribute unaligned_access, 0
	.attribute stack_align, 16
	.text
	.align	1
	.globl	classify
	.type	classify, @function
classify:
	slli	a5,a0,1
	slli	a1,a1,1
	add	a0,a5,a0
	slt	a0,a0,a1
	xori	a0,a0,1
	ret
	.size	classify, .-classify
	.ident	"GCC: (crosstool-NG esp-15.2.0_20251204) 15.2.0"
	.section	.note.GNU-stack,"",@progbits
