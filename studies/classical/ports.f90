! Small worked calculations in the same order as examples.evaluate.
program classical_examples
    use iso_fortran_env, only: input_unit, output_unit, dp => real64
    implicit none
    character(len=24) :: line, canonical
    integer :: status, n, samples(3)

    do
        ! Read a bounded record. List-directed input alone also accepts null
        ! fields, a slash terminator and repeat counts, all outside this grid.
        read(input_unit, '(a)', advance='no', size=n, iostat=status) line
        if (is_iostat_end(status) .and. n == 0) exit
        if (.not. is_iostat_eor(status) .or. n < 5 .or. n > 8) error stop 'expected x y z'
        if (verify(line, ' -012') /= 0) error stop 'expected integers in -2..2'
        read(line, *, iostat=status) samples
        if (status /= 0) error stop 'expected three integers'
        if (any(abs(samples) > 2)) error stop 'outside -2..2'
        write(canonical, '(i0,2(1x,i0))') samples
        if (canonical /= line .or. len_trim(canonical) /= n) error stop 'use one space between integers'
        write(output_unit, '(*(es26.17e3,1x))') evaluate(real(samples, dp))
    end do

contains
    elemental function bell(u) result(weight)
        real(dp), intent(in) :: u
        real(dp) :: weight
        weight = exp(-0.5_dp*u*u)
    end function

    elemental function shrink(u, penalty) result(coefficient)
        real(dp), intent(in) :: u, penalty
        real(dp) :: coefficient
        coefficient = sign(max(abs(u) - penalty, 0.0_dp), u)
    end function

    pure function evaluate(values) result(out)
        real(dp), intent(in) :: values(3)
        real(dp) :: out(36), x, y, z, weights(3), residual, votes(3), kernels(2), densities(3)
        real(dp), parameter :: normalizer = 1 / sqrt(2 * acos(-1.0_dp))
        logical :: left(3)
        x = values(1)
        y = values(2)
        z = values(3)

        ! Linear models. The QR design uses inputs [-1,0,1]. A constant
        ! feature of two gives the minimum-norm slope 2*mean(values)/5.
        weights = 1 / max(1.0_dp, abs(values))
        residual = z - x*y
        out(1) = (z-x) / 2
        out(2) = 2*sum(values) / 15
        out(3) = shrink(z-x, 1.0_dp) / 3
        out(4) = dot_product(weights, values) / sum(weights)
        out(5) = sum(values) - minval(values) - maxval(values)
        out(6) = y + x*residual / (0.85_dp + x*x)
        out(7) = y + 0.2_dp*x*residual
        out(8) = min(1.0_dp, max(-1.0_dp, residual))

        ! Smoothed class frequencies, posterior prediction, a symmetric
        ! two-component mixture and its E step, one-point GP and KDE.
        kernels = bell(x - [-1.0_dp, 1.0_dp])
        out(9) = (count(values > 0) + 1) / 5.0_dp
        out(10) = (abs(x) + 1) / (sum(abs(values)) + 3)
        out(11) = z*x*y / (1 + x*x)
        out(12) = normalizer*sum(kernels) / 2
        out(13) = kernels(2) / sum(kernels)
        out(14) = y*bell(z-x) / 1.25_dp
        out(15) = normalizer*sum(bell(z - values(:2))) / 2

        ! Split off x from [y,z]. Prune on a gain tie and let zero scores
        ! vote negative in the three-tree ensemble and weighted vote.
        votes = merge(1.0_dp, -1.0_dp, values > 0)
        out(16) = (2*x-y-z)**2 / 6
        out(17) = merge(1.0_dp, 0.0_dp, out(16) > 0.5_dp)
        out(18) = (3*x + 4*y + 2*z) / 9
        out(19) = merge(1.0_dp, 0.0_dp, sum(votes) > 0)
        out(20) = 2*votes(1) + votes(2) + votes(3)
        out(21) = x + 0.25_dp*((y+z)/2 - x)
        out(22) = 0.25_dp*x + 0.75_dp*y

        ! Projections and factorizations. The positive kernel axis points
        ! toward the second anchor, +1. The last step compares two paths.
        out(23) = (3*x + 4*y) / 5
        out(24) = out(23) / 2
        out(25) = x**3*y
        out(26) = (abs(x) + 2*abs(y)) / 5
        out(27) = shrink(x, 0.2_dp)
        out(28) = (kernels(2) - kernels(1)) / sqrt(2*(1-bell(2.0_dp)))
        out(29) = min(abs(x), abs(y)+abs(z))

        ! Centroids, medoids, linkage, inclusive unit neighbourhood and
        ! novelty scores. An empty left cluster keeps its old center at 0.
        left = values <= 0.5_dp
        densities = 1 / (1 + abs(values))
        out(30) = sum(values, mask=left) / max(1, count(left))
        out(31) = maxval(values) - minval(values)
        out(32) = min(abs(x-y), abs(x-z))
        out(33) = count(abs(values-x) <= 1)
        out(34) = 2.0_dp**(-6*(1+abs(x)) / 13)
        out(35) = (sum(kernels) - 1 - bell(2.0_dp)) / 2
        out(36) = sum(densities(2:)) / (2*densities(1))
    end function
end program
