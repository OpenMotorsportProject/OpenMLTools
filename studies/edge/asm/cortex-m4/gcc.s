	.cpu cortex-m4
	.arch armv7e-m
	.fpu fpv4-sp-d16
	.eabi_attribute 27, 1
	.eabi_attribute 28, 1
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
	mov	ip, #65	@ movhi
	smlabb	r0, r0, ip, r1
	mov	r1, #127	@ movhi
	smlabb	r2, r2, r1, r0
	mov	r1, #75	@ movhi
	smlabb	r0, r3, r1, r2
	subs	r0, r0, #161
	bx	lr
	.size	classify, .-classify
	.ident	"GCC: (GNU) 16.2.0"
