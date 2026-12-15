! Exact squared distances and class counts on the bounded run.py stream.
program iris
    use iso_fortran_env, only: i64 => int64, input_unit, output_unit, iostat_end
    implicit none
    integer(i64) :: x(4,150), totals(4,0:2), counts(0:2), q(4)
    integer :: label(150), n, tests, status, i, c, answer(3)
    character(256) :: line

    do
        read(input_unit, '(a)', iostat=status) line
        if (status == iostat_end) exit
        if (status /= 0) error stop "input error"
        n = 0
        tests = 0
        read(line, *, iostat=status) n, tests
        if (status /= 0 .or. n < 3 .or. n > 150 .or. tests < 1 .or. tests > 150) error stop "batch size"
        totals = 0
        counts = 0
        do i = 1, n
            x(:,i) = -1
            c = -1
            read(input_unit, '(a)', iostat=status) line
            if (status /= 0) error stop "missing training row"
            read(line, *, iostat=status) x(:,i), c
            if (status /= 0 .or. c < 0 .or. c > 2) error stop "training row"
            if (any(x(:,i) < 0) .or. any(x(:,i) > 255)) error stop "training range"
            label(i) = c
            totals(:,c) = totals(:,c) + x(:,i)
            counts(c) = counts(c) + 1
        end do
        if (any(counts == 0)) error stop "missing class"
        do i = 1, tests
            q = -1
            read(input_unit, '(a)', iostat=status) line
            if (status /= 0) error stop "missing query"
            read(line, *, iostat=status) q
            if (status /= 0 .or. any(q < 0) .or. any(q > 255)) error stop "query"
            answer = predict(q)
            write(output_unit, '(3(i0,1x))') answer
        end do
    end do

contains
    function predict(point) result(winners)
        integer(i64), intent(in) :: point(4)
        integer :: winners(3), votes(0:2), k, nearest, species, row
        integer(i64) :: numerator, denominator, best_num, best_den, distances(150)

        ! Cross-multiply to compare rational distances. Keep the lower class on ties.
        best_num = 0
        best_den = 1
        do species = 0, 2
            numerator = sum((point*counts(species)-totals(:,species))**2)
            denominator = counts(species)**2
            if (species == 0 .or. numerator*best_den < best_num*denominator) then
                winners(1) = species
                best_num = numerator
                best_den = denominator
            end if
        end do

        ! MINLOC and MAXLOC return the first match. Votes start at class zero.
        do row = 1, n
            distances(row) = sum((point-x(:,row))**2)
        end do
        votes = 0
        do k = 1, 3
            nearest = minloc(distances(:n), dim=1)
            if (k == 1) winners(2) = label(nearest)
            votes(label(nearest)) = votes(label(nearest))+1
            distances(nearest) = huge(0_i64)
        end do
        winners(3) = maxloc(votes, dim=1)-1
    end function
end program
