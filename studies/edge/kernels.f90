! Host port of the fixed-scale Iris margin and tabular updates.
! Validate the byte range before arithmetic and keep all products in int32.
program edge_kernels
    use iso_fortran_env, only: int32, input_unit, output_unit
    implicit none
    integer(int32) :: x(4)
    integer :: status, i, fields
    character(128) :: line

    do
        read(input_unit, '(a)', iostat=status) line
        if (is_iostat_end(status)) exit
        if (status /= 0) error stop 'input error'
        if (len_trim(line) == len(line)) error stop 'oversized row'
        if (verify(line, ' 0123456789-') /= 0) error stop 'integer inputs required'
        ! List-directed reads would otherwise silently ignore extra columns.
        fields = 0
        do i = 1, len_trim(line)
            if (line(i:i) /= ' ' .and. line(i+1:i+1) == ' ') fields = fields+1
        end do
        if (fields /= 4) error stop 'expected four integers'
        read(line, *, iostat=status) x
        if (status /= 0) error stop 'expected four integers'
        if (any(x < -128) .or. any(x > 127)) error stop 'signed bytes only'
        write(output_unit, '(*(i0,1x))') evaluate(x)
    end do

contains

    pure function evaluate(values) result(outputs)
        integer(int32), intent(in) :: values(4)
        integer(int32) :: outputs(11)
        integer(int32), parameter :: weights(4) = [65, 27, 127, 75], bias = -161
        integer, parameter :: retained(3) = [1, 3, 4], width = 3
        integer(int32) :: raw, lanes(4), target, td_error
        integer :: first, last

        ! A Q4 product rounded to nearest with exact halves away from zero.
        raw = values(1)*values(2)
        outputs(1) = sign((abs(raw)+8)/16, raw)
        outputs(2) = dot_product(values, weights)+bias
        outputs(3) = maxval(abs(values))
        outputs(4) = sum(values*weights, mask=abs(weights) >= 32)+bias
        outputs(5) = dot_product(values(retained), weights(retained))+bias

        ! Three-wide tiles leave a one-element tail. Array multiplication
        ! expresses the same four lanes without requiring a SIMD extension.
        outputs(6) = bias
        do first = 1, size(values), width
            last = min(first+width-1, size(values))
            outputs(6) = outputs(6) + dot_product(values(first:last), weights(first:last))
        end do
        lanes = values*weights
        outputs(7) = sum(lanes)+bias

        ! Store the arm mean and Q update in half units. The behavior policy
        ! logs the matching action with probability one quarter.
        outputs(8) = values(1)+values(2)
        target = values(3)+max(values(2), values(4))
        td_error = target-values(1)
        outputs(9) = 2*values(1)+td_error
        outputs(10) = target
        outputs(11) = merge(4*values(2), 0_int32, values(1) >= 0)
    end function
end program
