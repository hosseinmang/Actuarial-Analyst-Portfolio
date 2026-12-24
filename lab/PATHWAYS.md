# Associate to Fellow study map

Use this as an evidence index for practice. Each row links to a worked example and an assessment to attempt independently. The examples sample learning outcomes. They do not cover every syllabus objective, confer credits, demonstrate employment at a particular rank or certify experience.

## Choose a route

The [ASSA 2027 map](https://www.actuarialsociety.org.za/wp-content/uploads/2026/10/Qualification_Roadmap_2027.png) and [subject descriptions](https://www.actuarialsociety.org.za/qualification-roadmap/) distinguish technical, Associate and Fellow stages. For AMASSA follow A1, A2, A3 and the N111, N211 and N311 requirements. For FASSA add two F1 subjects, one F2 application and N411. A general insurance example is F103, F106 and F203. CERA has additional requirements.

For the [IFoA curriculum](https://actuaries.org.uk/qualify/curriculum/) use the core principles and practices below. The standard [Fellowship route](https://actuaries.org.uk/membership/types-of-membership/fellowship/) adds two SPs and one SA. A general insurance example is SP7, SP8 and SA3. The specialist table shows alternatives. The IFoA research route SA0 requires its own process. A project here is not an approved dissertation. Check applicable entry dates, exemptions, professional skills and experience with the relevant body. Topic pairings below do not assert cross-credit.

## Associate practice

| ASSA | IFoA topic | Evidence | Independent assessment |
|---|---|---|---|
| A111 | CS1 | [Motor GLM](models.R) | Derive the Poisson score for the intercept and explain why fitted counts balance. |
| A112 | CB2 | [Lending and arrears](credit.py) | Distinguish a demand response, loss of household income and borrower selection. Explain the limits of lagged rates. |
| A113 | CB1 | [Group service bridge](out/earnings.csv) | Rebuild the signed statement and distinguish earnings from cash available for dividends. |
| A211 | CM1 | [Payroll annuity](run.py) | Prove that equal growth and discount give ten times starting payroll. Reprice advance payments. |
| A212 | CS2 | [Survival](out/health.csv) | Explain censoring and why multiplying conditional survival gives survival to day 365. Challenge the independence assumption. |
| A213 | CM1 | [Living and death benefits](models.R) | Verify that the monthly death masses plus terminal survival sum to one. Assess immediate payment timing. |
| A214 | CM2 | [Replication](hedge.py) and [claims](validation.sql) | Derive risk-neutral weights and explain why the claims factors use observed experience instead. |
| A311 | CP1 | [Funding](out/funding.csv) and [capital](out/capital.csv) | Define the objective, stakeholders and feedback loop. Give a trigger that reverses the decision. |
| N111 | Modelling and professional foundations | [Scope register](../practice.md) | Identify the intended user, duty of care and a prohibited reuse. |
| N211 | CP3 | [Board case](README.md) | Explain the 8.46% threshold in 150 words without equations, then answer a director’s challenge. |
| N311 | CB3, CP2 and professional practice | [Checks](test_lab.py) and [audit trail](README.md) | Rebuild without the author, record a defect and retest. Role-play a disagreement between sales and risk. |

## Fellow practice

| ASSA principles and application | IFoA choices | Worked case | Further judgement required |
|---|---|---|---|
| F108, F201 | SP1, SA1 | [Health cash flows](out/health.csv) | Evaluate morbidity transitions, selection, exclusions and continuity of cover. |
| F102, F202 | SP2, SA2 | [Funeral pricing](../pricing.xlsx) and [contract balances](../results/csm.csv) | Specify matched exposure, lapse, expense and reinsurance assumptions. Challenge a price cut. |
| F103, F203 | SP7, SP8, SA3 | [Claims](out/scores.csv) and [pricing](out/pricing.csv) | Defend a method before a reserve committee. Explain why the motor data cannot calibrate Santam. |
| F108, F204 | SP4, SA4 | [GEPF funding](out/funding.csv) | Compare sponsor affordability and intergenerational equity under phased funding. |
| F105, F205 | SP5, SP6, SA7 | [Hedge](out/hedge.csv) | Explain delta, roll cost, counterparty exposure and the limits of a static liability strike. |
| F106 | SP9 | [Capital and liquidity](../sources.md) | Draw a joint recovery plan while separating company cash from group capital. |
| F107, F207 | SP10, SA10 | [Banking](out/credit.csv) | Challenge an interest-rate overlay and specify a loan-level alternative. See the [ASSA B100 and B200 arrangement](https://actuaries.org.uk/qualify/curriculum/banking/). |
| N411 | Fellow professional practice | [Review register](../practice.md) | Respond to pressure to suppress a failed model. Record whom to inform, why and when. |

## Practice outside the repository

ASSA N111 covers professional foundations, communication and modelling. N311 includes supervised work, business and legal awareness, reporting, presentation, general practice, strategy and professionalism. N411 includes further work and professionalism. Follow [ASSA work-based learning milestones](https://www.actuarialsociety.org.za/wp-content/uploads/2025/06/Work-Based-Learning-Requirements-for-NS-course-registrations-June-2025.pdf).

For IFoA check [PPD and professional skills](https://actuaries.org.uk/qualify/personal-and-professional-development/). For the standard post-2018 route plan for at least 24 months to Associate and a further 12 months after Associate confirmation for Fellow. Check Stage 1 before CB3 and Stage 2 before Associate application. Complete the applicable activities, reflections and sign-offs through the official process.

Keep actual work evidence private. Record date, authorised work, personal contribution, stakeholder feedback, learning, revised action and supervisor review. Leave unperformed activities blank. No supervisor, course, exemption or exam result has been recorded here.

## Next improvements

1. Add an external validation year from a separately published claims triangle and document any restatements.
2. Compare the regression with a robust credit model under identical cutoffs and a release lag.
3. Replace illustrative funding shocks with a documented joint return and salary model, retaining the original as a benchmark.
4. Extend each topic to a dated objective-level syllabus register and record evidence gaps honestly.
5. Obtain independent review for the high-impact cases and run the SAS and VBA checks in their native environments.
