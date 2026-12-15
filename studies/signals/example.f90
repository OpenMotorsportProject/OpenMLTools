! Four consecutive integer readings from 0 through 7.
! Output columns follow checks.project in checks.py.
program signal_examples
    use iso_fortran_env, only: input_unit, output_unit, dp => real64
    implicit none
    integer :: status, n, readings(4)
    character(len=16) :: line, canonical

    do
        ! A complete, bounded record prevents list-directed input from consuming
        ! a following row or expanding Fortran repetition syntax such as 4*1.
        read(input_unit, '(a)', advance='no', size=n, iostat=status) line
        if (is_iostat_end(status) .and. n == 0) exit
        if (.not. is_iostat_eor(status) .or. n /= 7) error stop 'expected a b c d'
        if (verify(line, ' 01234567') /= 0) error stop 'expected digits in 0..7'
        read(line, *, iostat=status) readings
        if (status /= 0) error stop 'expected four readings'
        write(canonical, '(i0,3(1x,i0))') readings
        if (canonical /= line) error stop 'use one space between digits'
        write(output_unit, '(*(es26.17e3,1x))') evaluate(readings)
    end do

contains
    pure function compensated(x) result(total)
        ! Neumaier summation keeps small terms between large opposite values.
        real(dp), intent(in) :: x(4)
        real(dp) :: total, correction, next, v, values(6)
        integer :: i
        values = [1e18_dp, x, -1e18_dp]
        total = 0
        correction = 0
        do i = 1, size(values)
            v = values(i)
            next = total + v
            if (abs(total) >= abs(v)) then
                correction = correction + ((total - next) + v)
            else
                correction = correction + ((v - next) + total)
            end if
            total = next
        end do
        total = total + correction
    end function

    pure function median4(x) result(middle)
        real(dp), intent(in) :: x(4)
        real(dp) :: middle
        ! The bounded readings and their half-integer deviations sum exactly.
        middle = (sum(x) - minval(x) - maxval(x)) / 2
    end function

    pure function warp(x) result(distance)
        real(dp), intent(in) :: x(4)
        real(dp) :: distance, cost(0:3,0:3)
        integer :: i, j
        cost = huge(1.0_dp)
        cost(0,0) = 0
        do j = 1, 3
            do i = 1, 3
                cost(i,j) = abs(x(i) - x(j+1)) + min(cost(i-1,j), cost(i,j-1), cost(i-1,j-1))
            end do
        end do
        distance = cost(3,3)
    end function

    pure function evaluate(raw) result(out)
        integer, intent(in) :: raw(4)
        real(dp) :: x(4), out(33), a, b, c, d, mean, delta, m2, cov, lo, hi, inner
        real(dp) :: high, prior, yes, residuals(0:1), observed, ap, auc
        real(dp) :: mx, my, xx, xy, innovation, level, trend, season(2), previous
        real(dp) :: state, variance, gain, weights(3), score, best
        integer :: histogram(0:7), sketch(0:2,2), hot(0:7), bit, correct, i, j, k, extreme
        integer, parameter :: labels(4) = [0, 1, 0, 1]

        x = real(raw, dp)
        a = x(1)
        b = x(2)
        c = x(3)
        d = x(4)
        mean = 0
        m2 = 0
        cov = 0
        histogram = 0
        sketch = 0
        do i = 1, 4
            delta = x(i) - mean
            mean = mean + delta / i
            m2 = m2 + delta * (x(i) - mean)
            ! Times are 0..i-1, so their running mean is (i-1)/2.
            cov = cov + delta * (i-1) / 2
            k = raw(i)
            histogram(k) = histogram(k) + 1
            sketch(mod(k,3),1) = sketch(mod(k,3),1) + 1
            sketch(k/3,2) = sketch(k/3,2) + 1
        end do
        out(1) = m2 / 4
        out(2) = compensated(x)
        out(3) = median4(abs(x - median4(x)))
        out(4) = maxval(x(2:)) - minval(x(2:))
        out(5) = cov / 4
        out(6) = histogram(raw(1))
        out(7) = min(sketch(mod(raw(1),3),1), sketch(raw(1)/3,2))

        ! Missing value, one-hot, training-only scale and four-point transforms.
        hot = 0
        hot(raw(1)) = 1
        out(8) = histogram(7)
        out(9) = hot(raw(2))
        lo = minval(x(:3))
        hi = maxval(x(:3))
        out(10) = d / 7
        if (hi > lo) out(10) = (d - lo) / (hi - lo)
        out(11) = b + 2*c
        out(12) = c - b
        out(13) = (a-c)**2 + (d-b)**2
        out(14) = (a+b-c-d) / 2
        out(15) = (c-d) / sqrt(2.0_dp)

        ! Grouped and nested folds, rolling evaluation and exact resampling.
        mx = sum(x(:3)) / 3
        my = sum(x(2:)) / 3
        inner = abs(2*b-c-d) + abs(2*c-b-d) + abs(2*d-b-c)
        out(16) = (c+d) / 2
        out(17) = merge(my, 0.0_dp, inner < 2*(b+c+d))
        out(18) = (abs(c-b) + abs(d-c)) / 2
        out(19) = (a-b)**2 / 8
        observed = abs(a+b-c-d)
        extreme = 1
        if (abs(a+c-b-d) >= observed) extreme = extreme + 1
        if (abs(a+d-b-c) >= observed) extreme = extreme + 1
        out(20) = extreme / 3.0_dp

        ! Classify at 0.5. For ranking, group ties for AP and split ties for AUC.
        correct = 0
        residuals = 0
        high = 0.5_dp
        do i = 1, 4
            bit = merge(1, 0, raw(i) >= 4)
            if (bit == labels(i)) correct = correct + 1
            residuals(bit) = residuals(bit) + x(i)/7 - labels(i)
            prior = 0.25_dp + 0.5_dp*high
            yes = prior * (1 + 2*bit)
            high = yes / (yes + (1-prior)*(3-2*bit))
        end do
        ap = 0
        auc = 0
        do i = 2, 4, 2
            ap = ap + real(sum(labels, mask=raw >= raw(i)), dp) / count(raw >= raw(i))
            do j = 1, 3, 2
                if (raw(i) > raw(j)) auc = auc + 1
                if (raw(i) == raw(j)) auc = auc + 0.5_dp
            end do
        end do
        out(21) = correct
        out(22) = ap / 2
        out(23) = auc / 4
        out(24) = sum(abs(residuals)) / 4
        out(25) = d + (a+b+c-lo-hi)

        ! AR fit, integrated moving average, additive period-two smoothing.
        xx = sum((x(:3)-mx)**2)
        xy = dot_product(x(:3)-mx, x(2:)-my)
        out(26) = my
        if (xx > 0) out(26) = my + xy/xx*(d-mx)
        innovation = 0
        do i = 2, 4
            innovation = x(i) - x(i-1) - innovation/2
        end do
        out(27) = d + innovation/2
        level = (a+b) / 2
        trend = 0
        season = x(:2) - level
        do i = 1, 2
            previous = level
            level = (x(i+2)-season(i)+previous+trend) / 2
            trend = (level-previous+trend) / 2
            season(i) = (x(i+2)-level+season(i)) / 2
        end do
        out(28) = level + trend + season(1)

        ! Kalman, particles, two-state posterior, earliest split and DTW.
        state = a
        variance = 1
        best = -1
        do i = 1, 3
            prior = variance + 1
            gain = prior / (prior+1)
            state = state + gain*(x(i+1)-state)
            variance = (1-gain)*prior
            score = (4*sum(x(:i)) - i*sum(x))**2 / (i*(4-i))
            if (score > best) then
                best = score
                out(32) = i
            end if
        end do
        weights = 1 / (1 + (x(:3)-d)**2)
        out(29) = state
        out(30) = dot_product(weights, x(:3)) / sum(weights)
        out(31) = high
        out(33) = warp(x)
    end function
end program
