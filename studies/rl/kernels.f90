program rl_kernels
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
        integer(int32) :: outputs(6), ratio, clipped
        associate(a => values(1), b => values(2), c => values(3), d => values(4))
            ratio = abs(a)
            clipped = max(8, min(12, ratio))
            outputs = [a+c+b, c+max(b,d), min(ratio*b, clipped*b), &
                       d*(c+b-a), c+min(b,d)-a, c+min(b,d)]
        end associate
    end function evaluate
end program rl_kernels
