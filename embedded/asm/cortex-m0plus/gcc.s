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
	@ link register save eliminated.
	lsls	r3, r0, #1
	adds	r3, r3, r0
	lsls	r2, r1, #1
	asrs	r0, r3, #31
	lsrs	r1, r1, #31
	cmp	r3, r2
	adcs	r0, r0, r1
	@ sp needed
	bx	lr
	.size	classify, .-classify
	.ident	"GCC: (GNU) 16.2.0"
