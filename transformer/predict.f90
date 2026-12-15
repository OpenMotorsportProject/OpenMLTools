! Single-query inference. The harness supplies packed weights, never labels.
program recall
    use iso_fortran_env, only: dp => real64, input_unit, output_unit, iostat_end
    implicit none
    integer :: packed(0:31), q, key(4), value(4), j, status
    character(512) :: line
    real(dp) :: w(0:31), scores(4), weights(4), z, logit

    packed = huge(1)
    read(input_unit, '(a)', iostat=status) line
    if (status /= 0) error stop "missing weights"
    read(line, *, iostat=status) packed
    if (status /= 0 .or. any(packed == huge(1))) error stop "expected 32 packed weights"
    w = real(packed, dp)/1000000
    do
        read(input_unit, '(a)', iostat=status) line
        if (status == iostat_end) exit
        if (status /= 0) error stop "input error"
        q = -1
        key = -1
        value = 0
        read(line, *, iostat=status) q, (key(j), value(j), j=1,4)
        if (status /= 0 .or. q < 0 .or. q > 3) error stop "query"
        do j = 0, 3
            if (count(key == j) /= 1) error stop "missing or repeated channel"
        end do
        if (any(value /= -1 .and. value /= 1)) error stop "event value"

        ! Each one-hot key selects a score from the query's four entries.
        scores = w(4*q+key)/2
        weights = exp(scores-maxval(scores))
        z = dot_product(weights, real(value,dp))/sum(weights) + w(16+q)
        logit = z
        do j = 20, 26, 6
            logit = logit + w(j+5)*max(0.0_dp, w(j+q)+w(j+4)*z)
        end do
        write(output_unit, '(es26.17e3)') logit
    end do
end program
