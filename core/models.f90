! Forty-two operations on one bounded triple, in oracle.py order.
program scalar_models
    use iso_fortran_env, only: dp => real64, input_unit, output_unit, iostat_end
    use ieee_arithmetic, only: ieee_is_finite
    implicit none
    real(dp) :: sample(3)
    character(256) :: line
    integer :: status

    do
        read(input_unit, '(a)', iostat=status) line
        if (status == iostat_end) exit
        if (status /= 0) error stop "input error"
        sample = huge(1.0_dp)
        read(line, *, iostat=status) sample
        if (status /= 0) error stop "expected a triple"
        if (.not. all(ieee_is_finite(sample))) error stop "nonfinite input"
        if (any(abs(sample) > 128)) error stop "outside the example range"
        write(output_unit, '(*(es26.17e3,1x))') evaluate(sample)
    end do

contains
    pure function evaluate(v) result(out)
        real(dp), intent(in) :: v(3)
        real(dp) :: out(42), x, y, z, total, energy, mean, variance, low, high, minmax, standard
        real(dp) :: weights(3), huber, ols, lasso, rnn, votes(3)
        integer :: i

        x = v(1)
        y = v(2)
        z = v(3)
        total = sum(v)
        energy = dot_product(v, v)
        mean = total / 3
        variance = sum((v-mean)**2) / 3
        low = minval(v)
        high = maxval(v)
        minmax = 0
        standard = 0
        if (high > low) minmax = (z-low)/(high-low)
        if (variance > 0) standard = (z-mean)/sqrt(variance)
        out(1:11) = [total, x-2*y+z, energy, mean, variance, low, high, total-low-high, &
                     minmax, standard, (x+y+2*z)/4]

        weights = exp(v-high)
        weights = weights/sum(weights)
        huber = merge(z*z/2, abs(z)-0.5_dp, abs(z) <= 1)
        out(12:19) = [sum(abs(v))/3, sqrt(energy/3), huber, max(0.0_dp,1-z), max(0.0_dp,z), &
                      1/(1+exp(-z)), weights(3), -log(weights(3))]

        ols = (z-x)/2
        lasso = sign(max(0.0_dp,abs(ols)-0.5_dp), ols)
        out(20:25) = [ols, (z-x)/3, lasso, x-(x*y-z)*y/8, merge(x+y/8, x, x*y < 1), &
                      merge(x+y, x, x*y <= 0)]

        out(26:32) = [1/(1+exp(-(x-2*y+1))), merge(1.0_dp, 0.0_dp, 3*x-2*y+1 > 0), &
                      exp(-((x-y)**2+(y-z)**2)/2), merge(1.0_dp, 0.0_dp, abs(x-1) < abs(x+2)), &
                      1/(1+exp(-2*(x+y))), exp(-(x-1)**2/2)-exp(-(x+1)**2/2), (x+y)/sqrt(2.0_dp)]

        votes = merge(1.0_dp, 0.0_dp, v > 0)
        out(33:37) = [votes(1), merge(votes(2), votes(3), x > 0), &
                      merge(1.0_dp, 0.0_dp, sum(votes) >= 2), &
                      merge(1.0_dp, 0.0_dp, sum(votes)+votes(1) >= 3), &
                      merge((x-2)/2, -2.0_dp, x <= 0)]

        rnn = 0
        do i = 1, 3
            rnn = tanh(v(i)+rnn/2)
        end do
        out(38:42) = [max(0.0_dp, x-2*y+1), max(0.0_dp, x-y)+max(0.0_dp, y-x), &
                      (x+2*y+z)/4, rnn, dot_product(v,weights)]
    end function
end program
