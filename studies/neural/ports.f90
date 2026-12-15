! Worked updates and four-event attention inference, Fortran 2008.
! Input rows are small integers. Reader parameters are in millionths.
program neural_steps
    use iso_fortran_env, only: dp => real64, input_unit, output_unit
    implicit none
    type :: dual
        real(dp) :: value, tangent
    end type

    character(256) :: line
    integer :: status, mode, parameters(3), query, events(4), i, fields
    real(dp) :: result(34), logits(3)
    integer :: label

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
        read(line, *, iostat=status) mode, parameters
        if (status /= 0) error stop 'expected mode and three parameters'
        select case (mode)
        case (0)
            if (fields /= 4) error stop 'expected three step values'
            if (any(parameters < -16) .or. any(parameters > 16)) error stop 'step input out of range'
            call examples(real(parameters, dp), result)
            write(output_unit, '(*(es26.17e3,1x))') result
        case (1)
            if (fields /= 9) error stop 'expected three weights, query and four padded events'
            read(line, *, iostat=status) mode, parameters, query, events
            if (status /= 0) error stop 'expected query and four padded events'
            if (query < 1 .or. query > 4) error stop 'invalid channel'
            if (any(events < -4) .or. any(events > 4)) error stop 'invalid event'
            if (any(parameters < -32000000) .or. any(parameters > 32000000)) error stop 'reader weight out of range'
            call reader(real(parameters, dp)/1e6_dp, query, events, logits, label)
            write(output_unit, '(3(es26.17e3,1x),i0)') logits, label
        case default
            error stop 'unknown row mode'
        end select
    end do

contains

    pure function multiply(a, b) result(ab)
        type(dual), intent(in) :: a, b
        type(dual) :: ab
        ab = dual(a%value*b%value, a%value*b%tangent + a%tangent*b%value)
    end function

    pure real(dp) function sigmoid(x)
        real(dp), intent(in) :: x
        sigmoid = 1/(1+exp(-x))
    end function

    pure real(dp) function attend(keys, values, query)
        real(dp), intent(in) :: keys(:), values(:), query
        real(dp) :: weights(size(keys))
        weights = query * keys
        weights = exp(weights - maxval(weights))
        attend = dot_product(weights, values)/sum(weights)
    end function

    pure subroutine examples(inputs, out)
        real(dp), intent(in) :: inputs(3)
        real(dp), intent(out) :: out(34)
        real(dp), parameter :: eps = 1e-8_dp, delta = 1._dp/1024
        integer :: t
        real(dp) :: x, y, z, velocity, accum, rms, first, second, gradient, mhat, vhat
        real(dp) :: hidden, mean, variance, gate, reset, cell, feature, keys(3), cache(3)
        type(dual) :: residual, squared

        x = inputs(1)
        y = inputs(2)
        z = inputs(3)
        ! 1:7. Minibatch average and six updates with gradients x then y.
        out(1) = (x+y)/2
        out(2:7) = z
        velocity = 0
        accum = 0
        rms = 0
        first = 0
        second = 0
        do t = 1, 2
            gradient = inputs(t)
            velocity = 0.9_dp*velocity + gradient
            accum = accum + gradient**2
            rms = 0.9_dp*rms + 0.1_dp*gradient**2
            first = 0.9_dp*first + 0.1_dp*gradient
            second = 0.99_dp*second + 0.01_dp*gradient**2
            mhat = first/(1-0.9_dp**t)
            vhat = second/(1-0.99_dp**t)
            out(2) = out(2) - 0.1_dp*velocity
            out(3) = out(3) - 0.1_dp*gradient/(sqrt(accum)+eps)
            out(4) = out(4) - 0.1_dp*gradient/(sqrt(rms)+eps)
            out(5) = out(5) - 0.1_dp*mhat/(sqrt(vhat)+eps)
            out(6) = out(6) - 0.1_dp*gradient/t
            out(7) = out(7) - 0.1_dp*max(-1._dp, min(1._dp, gradient))
        end do

        ! 8:9. Differentiate half squared error with respect to z.
        out(8) = (((z+delta)*x-y)**2 - ((z-delta)*x-y)**2)/(4*delta)
        residual = multiply(dual(z, 1._dp), dual(x, 0._dp))
        residual%value = residual%value-y
        squared = multiply(residual, residual)
        out(9) = squared%tangent/2

        ! 10:20. Local neural blocks, with one output per depthwise channel.
        hidden = tanh(x*z)
        mean = sum(inputs)/3
        variance = sum((inputs-mean)**2)/3
        gate = sigmoid(x+y)
        reset = sigmoid(x-y)
        cell = sigmoid(y)*z + sigmoid(x)*tanh(x-y)
        out(10) = z - 0.1_dp*(hidden-y)*(1-hidden**2)*x
        out(11) = (z-mean)/sqrt(variance+1e-5_dp)
        out(12) = merge(2*x, 0._dp, y > 0)
        out(13) = x+tanh(y*x+z)
        out(14:15) = [x-y, 2*y+z]
        out(16) = z - y/2 + x/4
        out(17) = gate*y + (1-gate)*tanh(x+reset*y)
        out(18) = gate*tanh(cell)
        out(19) = sum((inputs(1:2)-(x+y)/2)**2)/2
        out(20) = tanh(y+(x+z)/2)

        ! 21:25. Contrastive loss, masking, teacher, frozen feature, denoising.
        feature = tanh(x*y)
        out(21) = log(1+exp(x*(z-y)))
        out(22) = ((x+z)/2-y)**2
        out(23) = 0.9_dp*x + 0.1_dp*y
        out(24) = z - 0.1_dp*(z*feature-x)*feature
        out(25) = (z*(x+y)-x)**2

        ! 26:34. Two heads, positional key, causal prefix and cache extension.
        keys = inputs + sin([0._dp, 1._dp, 2._dp])
        out(26:27) = [attend(keys, inputs, z), attend(keys, inputs, -z)]
        out(28) = keys(3)
        cache(1:2) = [x, y+sin(1._dp)]
        out(29) = attend(cache(:2), inputs(:2), y)
        cache(3) = z+sin(2._dp)
        out(30) = attend(cache, inputs, z)
        out(31:32) = [(x+y)/2, z/2]
        out(33) = x+z*tanh(y*x)
        out(34) = 2*(sigmoid(x/2)-sigmoid(y/2))
    end subroutine

    pure real(dp) function vote(gain, direction, channel, tokens)
        real(dp), intent(in) :: gain
        integer, intent(in) :: direction, channel, tokens(4)
        real(dp) :: total, mass, weight
        integer :: j

        total = exp(3._dp)  ! Always-visible null token contributes no value.
        mass = 0
        do j = 1, size(tokens)
            if (tokens(j) == 0) cycle
            weight = merge(exp(gain), 1._dp, abs(tokens(j)) == channel)
            if (direction*tokens(j) > 0) mass = mass+weight
            total = total+weight
        end do
        vote = mass/total
    end function

    pure subroutine reader(weights, channel, tokens, scores, decision)
        real(dp), intent(in) :: weights(3)
        integer, intent(in) :: channel, tokens(4)
        real(dp), intent(out) :: scores(3)
        integer, intent(out) :: decision
        real(dp) :: margin

        margin = 10*(vote(weights(1), 1, channel, tokens)-vote(weights(2), -1, channel, tokens))
        scores = [-margin, weights(3), margin]
        ! The unknown class wins every tied maximum.
        decision = 0
        if (scores(1) > max(scores(2), scores(3))) decision = -1
        if (scores(3) > max(scores(1), scores(2))) decision = 1
    end subroutine
end program
