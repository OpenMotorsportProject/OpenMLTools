	.syntax	unified
	.eabi_attribute	67, "2.09"
	.cpu	cortex-m4
	.eabi_attribute	6, 13
	.eabi_attribute	7, 77
	.eabi_attribute	8, 0
	.eabi_attribute	9, 2
	.fpu	fpv4-sp-d16
	.eabi_attribute	27, 1
	.eabi_attribute	36, 1
	.eabi_attribute	34, 1
	.eabi_attribute	17, 1
	.eabi_attribute	20, 1
	.eabi_attribute	21, 1
	.eabi_attribute	23, 3
	.eabi_attribute	24, 1
	.eabi_attribute	25, 1
	.eabi_attribute	28, 1
	.eabi_attribute	38, 1
	.eabi_attribute	14, 0
	.file	"classify.f6d2076ffa9d329-cgu.0"
	.section	.text.classify,"ax",%progbits
	.globl	classify
	.p2align	2
	.type	classify,%function
	.code	16
	.thumb_func
classify:
	.fnstart
	.save	{r7, lr}
	push	{r7, lr}
	.setfp	r7, sp
	mov	r7, sp
	add.w	r12, r0, r0, lsl #6
	movs	r0, #27
	rsb	r2, r2, r2, lsl #7
	smlabb	r0, r1, r0, r12
	add	r0, r2
	movs	r1, #75
	smlabb	r0, r3, r1, r0
	subs	r0, #161
	pop	{r7, pc}
.Lfunc_end0:
	.size	classify, .Lfunc_end0-classify
	.cantunwind
	.fnend

	.ident	"rustc version 1.95.0 (59807616e 2026-04-14)"
	.section	".note.GNU-stack","",%progbits
	.eabi_attribute	30, 1
