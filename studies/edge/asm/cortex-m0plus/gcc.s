	.cpu cortex-m0plus
	.arch armv6s-m
	.fpu softvfp
	.eabi_attribute 20, 1
	.eabi_attribute 21, 1
	.eabi_attribute 23, 3
	.eabi_attribute 24, 1
	.eabi_attribute 25, 1
	.eabi_attribute 26, 1
	.eabi_attribute 30, 2
	.eabi_attribute 34, 0
	.eabi_attribute 18, 4
	.file	"classify.c"
	.text
	.align	1
	.p2align 2,,3
	.global	classify
	.syntax unified
	.code	16
	.thumb_func
	.type	classify, %function
classify:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, lr}
	movs	r4, r0
	@ sp needed
	lsls	r0, r0, #6
	adds	r0, r0, r4
	lsls	r4, r1, #1
	adds	r1, r4, r1
	lsls	r4, r1, #3
	adds	r1, r1, r4
	adds	r0, r0, r1
	lsls	r1, r2, #7
	subs	r1, r1, r2
	lsls	r2, r3, #2
	adds	r3, r2, r3
	lsls	r2, r3, #4
	adds	r0, r0, r1
	subs	r3, r2, r3
	adds	r0, r0, r3
	subs	r0, r0, #161
	pop	{r4, pc}
	.size	classify, .-classify
	.ident	"GCC: (GNU) 16.2.0"
