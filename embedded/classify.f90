! Host implementation. Emit one 256-digit row per x, in increasing y order.
program all_pairs
    use iso_fortran_env, only: int32, output_unit
    implicit none
    integer(int32) :: x, y

    do x = -128, 127
        write(output_unit, '(256i1)') (classify(x, y), y = -128, 127)
    end do

contains

    pure integer(int32) function classify(a, b)
        integer(int32), intent(in) :: a, b
        integer(int32) :: margin
        ! The difference of the squared distances is four times the margin.
        margin = 3*a - 2*b + 1
        classify = merge(1_int32, 0_int32, margin > 0)
    end function
end program
