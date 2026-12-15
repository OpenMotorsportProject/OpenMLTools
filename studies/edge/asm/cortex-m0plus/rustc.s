	.syntax	unified
	.eabi_attribute	67, "2.09"
	.cpu	cortex-m0plus
	.eabi_attribute	6, 12
	.eabi_attribute	7, 77
	.eabi_attribute	8, 0
	.eabi_attribute	9, 1
	.eabi_attribute	34, 0
	.eabi_attribute	17, 1
	.eabi_attribute	20, 1
	.eabi_attribute	21, 1
	.eabi_attribute	23, 3
	.eabi_attribute	24, 1
	.eabi_attribute	25, 1
	.eabi_attribute	38, 1
	.eabi_attribute	14, 0
	.file	"classify.f6d2076ffa9d329-cgu.0"
	.section	.text.classify,"ax",%progbits
	.globl	classify
	.p2align	1
	.type	classify,%function
	.code	16
	.thumb_func
classify:
	.fnstart
	.save	{r4, r6, r7, lr}
	push	{r4, r6, r7, lr}
	.setfp	r7, sp, #8
	add	r7, sp, #8
	movs	r4, #27
	muls	r4, r1, r4
	movs	r1, #65
	muls	r1, r0, r1
	adds	r0, r1, r4
	movs	r1, #127
	muls	r1, r2, r1
	adds	r0, r0, r1
	movs	r1, #75
	muls	r1, r3, r1
	adds	r0, r0, r1
	subs	r0, #161
	pop	{r4, r6, r7, pc}
.Lfunc_end0:
	.size	classify, .Lfunc_end0-classify
	.cantunwind
	.fnend

	.ident	"rustc version 1.95.0 (59807616e 2026-04-14)"
	.section	".note.GNU-stack","",%progbits
	.eabi_attribute	30, 1
