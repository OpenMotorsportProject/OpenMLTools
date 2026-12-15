	.cpu cortex-m3
	.arch armv7-m
	.fpu softvfp
	.eabi_attribute 20, 1
	.eabi_attribute 21, 1
	.eabi_attribute 23, 3
	.eabi_attribute 24, 1
	.eabi_attribute 25, 1
	.eabi_attribute 26, 1
	.eabi_attribute 30, 2
	.eabi_attribute 34, 1
	.eabi_attribute 18, 4
	.file	"classify.c"
	.text
	.align	1
	.p2align 2,,3
	.global	classify
	.syntax unified
	.thumb
	.thumb_func
	.type	classify, %function
classify:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	@ link register save eliminated.
	add	r1, r1, r1, lsl #1
	add	r1, r1, r1, lsl #3
	add	r0, r0, r0, lsl #6
	add	r0, r0, r1
	rsb	r2, r2, r2, lsl #7
	add	r3, r3, r3, lsl #2
	add	r0, r0, r2
	rsb	r3, r3, r3, lsl #4
	add	r0, r0, r3
	subs	r0, r0, #161
	bx	lr
	.size	classify, .-classify
	.ident	"GCC: (GNU) 16.2.0"
