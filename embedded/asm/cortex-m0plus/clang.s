	.syntax	unified
	.eabi_attribute	67, "2.09"	@ Tag_conformance
	.cpu	cortex-m0plus
	.eabi_attribute	6, 12	@ Tag_CPU_arch
	.eabi_attribute	7, 77	@ Tag_CPU_arch_profile
	.eabi_attribute	8, 0	@ Tag_ARM_ISA_use
	.eabi_attribute	9, 1	@ Tag_THUMB_ISA_use
	.eabi_attribute	34, 0	@ Tag_CPU_unaligned_access
	.eabi_attribute	17, 1	@ Tag_ABI_PCS_GOT_use
	.eabi_attribute	20, 1	@ Tag_ABI_FP_denormal
	.eabi_attribute	21, 0	@ Tag_ABI_FP_exceptions
	.eabi_attribute	23, 3	@ Tag_ABI_FP_number_model
	.eabi_attribute	24, 1	@ Tag_ABI_align_needed
	.eabi_attribute	25, 1	@ Tag_ABI_align_preserved
	.eabi_attribute	38, 1	@ Tag_ABI_FP_16bit_format
	.eabi_attribute	18, 4	@ Tag_ABI_PCS_wchar_t
	.eabi_attribute	26, 2	@ Tag_ABI_enum_size
	.eabi_attribute	14, 0	@ Tag_ABI_PCS_R9_use
	.file	"classify.c"
	.text
	.globl	classify                        @ -- Begin function classify
	.p2align	2
	.type	classify,%function
	.code	16
	.thumb_func
classify:                               @ @classify
	.fnstart
@ %bb.0:
	movs	r2, #3
	muls	r2, r0, r2
	lsls	r0, r1, #1
	subs	r0, r2, r0
	ldr	r1, .LCPI0_0
	cmp	r0, r1
	blo	.LBB0_2
@ %bb.1:
	movs	r0, #0
	bx	lr
.LBB0_2:
	movs	r0, #1
	bx	lr
	.p2align	2
@ %bb.3:
.LCPI0_0:
	.long	638                             @ 0x27e
.Lfunc_end0:
	.size	classify, .Lfunc_end0-classify
	.cantunwind
	.fnend
                                        @ -- End function
	.ident	"Homebrew clang version 23.1.7"
	.section	".note.GNU-stack","",%progbits
	.addrsig
	.eabi_attribute	30, 1	@ Tag_ABI_optimization_goals
