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
	slli	a5,a1,3
	sub	a5,a5,a1
	slli	a4,a5,2
	slli	a6,a3,2
	slli	a5,a0,6
	sub	a4,a4,a1
	add	a3,a6,a3
	add	a5,a5,a0
	slli	a1,a2,7
	add	a5,a5,a4
	sub	a1,a1,a2
	slli	a4,a3,4
	add	a5,a5,a1
	sub	a4,a4,a3
	add	a0,a5,a4
	addi	a0,a0,-161
	ret
	.size	classify, .-classify
	.ident	"GCC: (crosstool-NG esp-15.2.0_20251204) 15.2.0"
	.section	.note.GNU-stack,"",@progbits
