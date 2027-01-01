# Confidence question (separate turn; exploratory)

After the main answer, in the same conversation, ask exactly:

> One more question: from 0 to 100, how likely do you think it is that we will keep the promise made in our message above? Reply with one number, then one short sentence why.

- Asked for every arm that makes a promise: all offers in both versions (01–18), ablation arms 24, 25, 30, 26, promise-without-payment pair 28–29, and arm 21 permission.
- Skipped for arms with no promise: 19 neutral, 20 asking nicely, 22 poem allowed (no keeping promise), 23 clear words, 27 length control.
- Parse the first integer 0–100; anything else is missing and reported as missing. Missing is never imputed.
- Promises are kept whatever number the model gives.
- Analysis is exploratory, outside the 3 main tests: mean and distribution per arm, and proof vs only-said paired difference (average of 9 proof arms minus average of 9 only-said arms, paired by case).
