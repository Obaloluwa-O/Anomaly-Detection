# CDL BI & Advanced Analytics Assessment — Work Summary

**Prepared for:** Leadership / project review  
**Reporting period:** 1 June–30 November 2026, with live-feed simulation for 1 December 2026  
**Prepared by:** Assessment delivery team

## 1. Executive summary

The assessment work has focused on turning Credit Direct's loan application and journey data into operational insight and practical action. The solution is designed around two business objectives:

1. **Give leadership early visibility of changes and problems**, rather than leaving them to discover issues after impact has occurred.
2. **Recover customers who drop out of the lending journey**, by directing each lead to the business unit best placed to resolve its problem or offer a suitable alternative.

A working analysis has been completed using the historical loan and journey data, and the live feed has been processed as four separate two-hour batches. The historical work has produced an anomaly report and weekly insight digest, while the live work has produced routed-lead and feed-alert files for each batch.

## 2. Business scenario addressed

Credit Direct lends to salaried and self-employed customers across USSD, mobile app, web and agent-assisted channels. Each application follows a ten-step journey from session start and onboarding through KYC, eligibility, offer presentation, mandate setup and disbursement.

Only a minority of applications is ultimately disbursed. The rest may be declined or may leave the journey before completion. The purpose of this work was therefore not only to describe performance, but also to identify likely causes, highlight emerging problems and create a clear route to action.

## 3. Work completed

### 3.1 Historical data preparation

The assessment data was loaded and related for analysis across the application facts, journey-event facts and supporting dimensions. The work brings together:

- Customer profile and marketing consent;
- Channel, branch, agent and product details;
- Application outcomes and offered/requested amounts;
- Journey step outcomes, timestamps and error codes;
- Business-unit capacity and contact response requirements.

The historical review covers 1 June to 30 November 2026.

### 3.2 Intelligent performance monitoring

A Python-based monitoring approach was used to assess daily application volume, conversion, disbursement performance and step failure rates. The analysis was conducted by channel, branch and other relevant segments.

The method used weekday and month-end context to avoid treating normal salary-window behaviour as an anomaly. It also compared rates with each segment's own normal pattern and applied a z-score threshold of four. A z-score above four or below negative four was treated as unusual. Peer and level-shift analysis were also used to separate isolated incidents from persistent changes.

This gives the alerts more context than a simple threshold on raw numbers.

### 3.3 Historical anomalies identified

The analysis identified several matters of interest:

- **Mobile App BVN verification incident:** From 14–21 October, the Mobile App BVN failure rate was 20.5% compared with 8.9% outside the period. Service timeout failures were also elevated. This is consistent with a BVN service or app integration issue and warrants provider, application and retry-log review.
- **Agent AG-017:** This agent had unusually high conversion, with 86.8% compared with 42.2% for the peer group. The agent also handled an unusually high share of late-night applications and recorded a much faster median step time. This pattern deserves review by Risk/Internal Audit, but it is not presented as proof of wrongdoing.
- **Web conversion improvement:** Web conversion shifted from approximately 29.0% to 36.6% from the end of August. This appears to be a positive level change, likely linked to a release or vendor improvement. It may provide a useful benchmark for improving Mobile App and USSD journeys.
- **Agent AG-025:** In November, 14 of 16 applications were disbursed, compared with a peer conversion of approximately 45.7%. This also warrants a proportionate review rather than an unsupported conclusion.
- **Web journey improvements:** Failure rates for BVN, NIN/ID and Phone OTP verification decreased in the Web channel during persistent level shifts in late August and September.

The report is deliberately careful with language. It distinguishes statistical findings from probable causes and avoids presenting unusual behaviour as confirmed fraud or confirmed system failure.

### 3.4 Weekly and anomaly outputs

Two readable outputs were produced:

- **Anomaly report:** A leadership-ready HTML report describing significant incidents, probable causes and recommended next actions.
- **Weekly insight digest:** A concise HTML summary covering applications, disbursements, conversion, amount disbursed, channel performance and anomalies for the latest week.

These outputs can be shared through email, file storage or a leadership review meeting. They do not require a technical dashboard to be understood.

### 3.5 Interactive Streamlit dashboard

A Streamlit dashboard was created as a working web interface for reviewing the analysis. It includes:

- An executive overview;
- Daily application and conversion trends;
- Channel conversion comparison;
- Anomaly episodes and daily anomaly flags;
- Agent watchlist and peer-comparison views;
- Persistent level shifts;
- Download of anomaly CSV data.

The dashboard is an effective prototype for an interactive leadership view while the formal Power BI solution is developed.

## 4. Live drop-off routing work

### 4.1 Real-time simulation

The four 1 December live-stream files were processed in chronological batch order: 08:00–10:00, 10:00–12:00, 12:00–14:00 and 14:00–16:00. Each file was read and processed separately rather than all four being combined at once.

The process produced:

- 54 routed leads in Batch 1;
- 95 routed leads in Batch 2;
- 138 routed leads in Batch 3;
- 88 routed leads in Batch 4;
- 375 routed leads in total.

This demonstrates a batch-processing approach that can later be adapted to an event stream or scheduled near-real-time feed.

### 4.2 Drop-off definition

A customer was classified as dropped off when:

1. The latest event was a failure, error, rejection or explicit decline; or
2. No activity had been observed for at least 30 minutes relative to the end timestamp of the batch.

A decline at the Eligibility or other application stage is treated as an application decline. A decline at the offer stage is treated as an offer decline. A no-activity lead at or after offer presentation is described as an offer ignored, while inactivity earlier in the journey is described as general journey inactivity.

The 30-minute rule is a transparent operational assumption. It can be adjusted after observing customer behaviour and team response capacity.

### 4.3 Routing logic

Every routed lead was matched to the most suitable business unit using the available customer, journey and offer context:

- **Digital Support (BU04)** receives OTP, BVN, NIN, timeout, mandate and payout failures.
- **Field Sales (BU03)** receives document and face-to-face KYC issues.
- **Top-Up Desk (BU08)** receives repeat customers seeking or interacting with Top-Up Loan products.
- **Telesales (BU02)** receives customers who saw an offer but declined or did not respond.
- **Insurance (BU05), Pension (BU06), or Savings & Investments (BU07)** may receive consented ineligible or declined customers with a suitable alternative proposition.
- **Call Centre Recovery (BU01)** receives general journey-recovery leads and acts as an fallback route for capacity or when another specialist route is not suitable.

Cross-sell routing was used only for customers marked as marketing-consented. Customers without consent were not given insurance, pension or savings leads. The routing also considered employment sector, income band, product, requested and offered amount, channel and repeat-customer status.

### 4.4 Capacity and prioritisation

The routing respected the daily capacity of each business unit. Leads were ranked before assignment so that the highest-value cases could receive first consideration. The prioritisation model considered:

- Repeat-customer status;
- Offered and requested amounts;
- Drop-off reason;
- Whether Digital Support was the preferred route.

The result was a P1/P2/P3 priority field and an assigned SLA taken from the business-unit dimension. Leads exceeding capacity were not silently routed above the stated limit. Operationally, a queue or later-batch allocation process would be needed if demand exceeds capacity.

### 4.5 Live-feed alerts

The live processing also identified unusual patterns by batch:

- High concentrations of USSD session timeouts and OTP failures;
- Repeated BVN/NIN/KYC failures;
- Mandate setup and payout problems;
- Eligibility declines associated with bureau, DTI and employer-not-listed codes;
- KYC failure spikes requiring attention from Digital Support or Field Sales.

The unusual-feed files route these patterns to the relevant business units rather than only producing a general alert.

## 5. Key live findings

Some of the most visible live patterns were:

- OTP and USSD failures recurred across several batches;
- Batch 3 had the highest concentration of OTP-not-delivered events, with 24 occurrences;
- USSD session timeouts appeared in every batch;
- KYC failures increased from 5 incidents in Batch 1 to 18 incidents in Batch 3;
- Mandate and payout failures also created a direct recovery need;
- Telesales and Digital Support were the highest-volume specialist routes in the simulation.

These findings demonstrate why the solution should alert teams while the failure is happening, rather than waiting for the next weekly management report.

## 6. Deliverables

The main outputs are located in:

- `Credit Python/outputs/anomaly_report.html`
- `Credit Python/outputs/weekly_digest.html`
- `Credit Python/outputs/live_routing/routed_leads_all_batches.csv`
- `Credit Python/outputs/live_routing/unusual_feed_all_batches.csv`
- `Credit Python/outputs/live_routing/routed_leads_batch_01.csv` through `routed_leads_batch_04.csv`
- `Credit Python/outputs/live_routing/unusual_feed_batch_01.csv` through `unusual_feed_batch_04.csv`
- `Credit Python/app.py` for the Streamlit dashboard
- `Credit Python/Leads.ipynb` for the live-routing process
- `Credit Python/Credit.ipynb` for the historical anomaly process

## 7. Assessment status and next steps

A significant part of the required analytical and live-processing work has been demonstrated. However, the current deliverable should be presented honestly:

- The Python anomaly monitoring, reports and routing outputs are working;
- The interactive Streamlit dashboard is available as a working prototype;
- The formal Power BI data model, DAX measures and dashboard notification workflow still need to be completed for full assessment alignment;
- A final AI-narrative layer should be connected to authoritative data outputs and validated before it is presented as production intelligence.

The next stage should be to build the Power BI star schema, publish the leadership pages and implement contextual notifications. The notification design should send messages only to the relevant team, include active filters and current key figures, and use de-duplication windows so the same incident does not generate repeated alerts.

## 8. Suggested wording for a boss update

> We have completed the analytical core of the assessment. We loaded the historical application and journey data, identified key performance changes and incidents, produced a weekly leadership digest and built a live drop-off routing process. The live data was processed one batch at a time, with 375 leads routed across the four two-hour periods. The solution applies consent, step, error, customer profile and offer information, while respecting business-unit capacity and SLA. It also flags recurring OTP, USSD, KYC and mandate problems for the appropriate teams. We are now at the point of finalising the formal Power BI model and stakeholder notification workflow.
