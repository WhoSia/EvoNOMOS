package main

// SignAgreementOf compares the constructed analytic prediction of sign for the
// dip-concrete edit difference, 1 - r(k+1) (negative iff r > 1/(k+1)), with
// the observed sign of delta q per eligible field cohort. Exploratory only.
func SignAgreementOf(rows []FieldRow) SignAgreement {
	sa := SignAgreement{Rule: "predicted sign of constructed dip-concrete edit difference 1 - r_hat*(k+1); observed sign of delta q (after - before); tie when the observed sign is 0"}
	for _, r := range rows {
		rh, k := r.RHat(), float64(r.K)
		pred := sign(1 - rh*(k+1))
		obs := sign(r.DeltaQ)
		row := SignRow{
			ID: r.ID(), Repo: r.Repo, K: r.K, RHat: rh,
			Threshold: 1 / (k + 1), PredictedSign: pred, ObservedSign: obs,
		}
		switch {
		case obs == 0:
			row.Label = "tie"
			sa.Tie++
		case obs == pred:
			row.Label = "agree"
			sa.Agree++
		default:
			row.Label = "disagree"
			sa.Disagree++
		}
		sa.Rows = append(sa.Rows, row)
	}
	return sa
}
