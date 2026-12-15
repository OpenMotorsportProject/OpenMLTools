! Recompute Norris, Fisher, and three classification protocols from the
! sufficient statistics, integer Iris coordinates, labels and fold assignment.
program historical
    use iso_fortran_env, only: dp => real64, i64 => int64, input_unit, output_unit
    implicit none
    integer, parameter :: observations = 150, channels = 4, species = 3
    type :: classifier
        logical :: included(observations)
        integer :: sizes(species)
        real(dp) :: mean(channels,species), variance(channels,species)
        real(dp) :: scatter(channels,channels,species)
        real(dp) :: common(channels,channels), individual(channels,channels,species)
    end type

    integer :: label(observations), fold(observations), row, status, i
    integer :: full(7), held(7), grouped(7)
    real(dp) :: points(channels,observations)
    logical :: mask(observations)
    type(classifier) :: all_rows, leave_one_out, by_fold(0:4)

    call norris()
    points = -1
    label = -1
    fold = -1
    do row = 1, observations
        read(input_unit, *, iostat=status) points(:,row), label(row), fold(row)
        if (status /= 0) error stop "incomplete Iris fixture"
    end do
    if (any(label < 1 .or. label > species)) error stop "invalid species"
    if (any(fold < 0 .or. fold > 4)) error stop "invalid fold"
    if (any(points < 0 .or. points > 255)) error stop "invalid Iris measurement"

    mask = .true.
    call fit(all_rows, mask)
    call fisher(all_rows)
    do i = 0, 4
        call fit(by_fold(i), fold /= i)
    end do
    do row = 1, observations
        mask(row) = .false.
        call fit(leave_one_out, mask)
        mask(row) = .true.
        full = classify(all_rows, points(:,row))
        held = classify(leave_one_out, points(:,row))
        grouped = classify(by_fold(fold(row)), points(:,row))
        ! Emit 1-NN, LDA and QDA for both historical protocols.
        write(output_unit, '(13(i0,1x))') full([3,6,7]), held([3,6,7]), grouped
    end do

contains
    subroutine norris()
        integer(i64) :: n, sx, sy, xx, xy, yy, a, b, c, det, sums(6)
        real(dp) :: xbar, ybar, sxx, sxy, slope, intercept, sse, ssr, mse
        integer :: code
        sums = 0
        read(input_unit, *, iostat=code) sums
        if (code /= 0 .or. any(sums <= 0)) error stop "missing Norris sums"
        n = sums(1)
        sx = sums(2)
        sy = sums(3)
        xx = sums(4)
        xy = sums(5)
        yy = sums(6)
        ! Bound the intermediates before any integer multiplication.
        if (n /= 36 .or. max(sx,sy) > 200000 .or. max(xx,xy,yy) > 2000000000) error stop "Norris input range"
        a = n*xx - sx*sx
        b = n*xy - sx*sy
        c = n*yy - sy*sy
        ! a*c-b**2 overflows int64. Subtract the first column from the
        ! second before forming the same determinant for these six sums.
        if (abs(c+a-2*b) > 10000000 .or. abs(b-a) > 1000000000) error stop "Norris determinant range"
        det = a*(c+a-2*b) - (b-a)**2
        if (a <= 0 .or. det <= 0) error stop "invalid calibration"
        xbar = real(sx,dp)/(10*n)
        ybar = real(sy,dp)/(10*n)
        sxx = real(a,dp)/(100*n)
        sxy = real(b,dp)/(100*n)
        slope = sxy/sxx
        intercept = ybar-slope*xbar
        sse = real(det,dp)/(100*n*a)
        ssr = slope*sxy
        mse = sse/(n-2)
        write(output_unit, '(*(es26.17e3,1x))') intercept, slope, sqrt(mse*(1.0_dp/n+xbar**2/sxx)), &
            sqrt(mse/sxx), sqrt(mse), ssr/(sse+ssr), ssr, sse, mse, ssr/mse
    end subroutine

    function factor(matrix) result(lower)
        real(dp), intent(in) :: matrix(channels,channels)
        real(dp) :: lower(channels,channels), entry
        integer :: r, k
        lower = 0
        do r = 1, channels
            do k = 1, r
                entry = matrix(r,k) - dot_product(lower(r,:k-1),lower(k,:k-1))
                if (k == r) then
                    if (entry <= 0) error stop "singular covariance"
                    lower(r,k) = sqrt(entry)
                else
                    lower(r,k) = entry/lower(k,k)
                end if
            end do
        end do
    end function

    function whiten(lower, rhs) result(z)
        real(dp), intent(in) :: lower(channels,channels), rhs(channels)
        real(dp) :: z(channels)
        integer :: k
        do k = 1, channels
            z(k) = (rhs(k)-dot_product(lower(k,:k-1),z(:k-1)))/lower(k,k)
        end do
    end function

    subroutine fit(model, keep)
        type(classifier), intent(out) :: model
        logical, intent(in) :: keep(observations)
        integer :: r, k, c
        real(dp) :: delta(channels)
        model%included = keep
        model%mean = 0
        model%scatter = 0
        do c = 1, species
            model%sizes(c) = count(keep .and. label == c)
            if (model%sizes(c) < 2) error stop "insufficient training data"
            do r = 1, observations
                if (keep(r) .and. label(r) == c) model%mean(:,c) = model%mean(:,c)+points(:,r)
            end do
            model%mean(:,c) = model%mean(:,c)/model%sizes(c)
            do r = 1, observations
                if (.not. keep(r) .or. label(r) /= c) cycle
                delta = points(:,r)-model%mean(:,c)
                do k = 1, channels
                    model%scatter(:,k,c) = model%scatter(:,k,c) + delta*delta(k)
                end do
            end do
            ! Naive Bayes uses the ML diagonal. QDA uses the sample covariance.
            do k = 1, channels
                model%variance(k,c) = model%scatter(k,k,c)/model%sizes(c)
            end do
            model%individual(:,:,c) = factor(model%scatter(:,:,c)/(model%sizes(c)-1))
        end do
        model%common = factor(sum(model%scatter,dim=3)/(count(keep)-species))
    end subroutine

    subroutine fisher(model)
        type(classifier), intent(in) :: model
        integer :: k
        real(dp) :: scatter(channels,channels), lower(channels,channels), z(channels), direction(channels)
        ! Report centimetres and squared centimetres, matching Tables II and III.
        scatter = sum(model%scatter(:,:,1:2), dim=3)/100
        lower = factor(scatter)
        z = whiten(lower,(model%mean(:,2)-model%mean(:,1))/10)
        do k = channels, 1, -1
            direction(k) = (z(k)-dot_product(lower(k+1:,k),direction(k+1:)))/lower(k,k)
        end do
        do k = 1, 2
            write(output_unit, '(*(es26.17e3,1x))') model%mean(:,k)/10
        end do
        do k = 1, channels
            write(output_unit, '(*(es26.17e3,1x))') scatter(k,:)
        end do
        write(output_unit, '(*(es26.17e3,1x))') direction/direction(1)
    end subroutine

    function classify(model, x) result(pred)
        type(classifier), intent(in) :: model
        real(dp), intent(in) :: x(channels)
        integer :: pred(7), votes(species), c, k, nearest, r
        real(dp) :: distance(observations), delta(channels), z(channels)
        real(dp) :: centroid(species), nb(species), lda(species), qda(species)

        pred(1) = maxloc(model%sizes,dim=1)
        do c = 1, species
            delta = x-model%mean(:,c)
            centroid(c) = sum(delta**2)
            nb(c) = sum(log(model%variance(:,c)) + delta**2/model%variance(:,c))
            ! Equal priors. The LDA log determinant is constant across classes.
            lda(c) = sum(whiten(model%common,delta)**2)
            z = whiten(model%individual(:,:,c),delta)
            qda(c) = dot_product(z,z)
            do k = 1, channels
                qda(c) = qda(c) + 2*log(model%individual(k,k,c))
            end do
        end do
        pred(2) = minloc(centroid,dim=1)
        distance = huge(1.0_dp)
        do r = 1, observations
            if (model%included(r)) distance(r) = sum((x-points(:,r))**2)
        end do
        votes = 0
        do k = 1, 3
            nearest = minloc(distance,dim=1)
            if (k == 1) pred(3) = label(nearest)
            votes(label(nearest)) = votes(label(nearest))+1
            distance(nearest) = huge(1.0_dp)
        end do
        pred(4) = maxloc(votes,dim=1)
        pred(5) = minloc(nb,dim=1)
        pred(6) = minloc(lda,dim=1)
        pred(7) = minloc(qda,dim=1)
    end function
end program
