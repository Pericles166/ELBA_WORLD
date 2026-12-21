# HWS 3.4 institution procedure contract

Procedures are versioned state records linked to one institution. Supported procedure families are executive council, parliamentary vote, monarchical assent, military command, and bureaucratic rule. Each procedure declares eligible offices, vote weights, quorum, approval threshold, veto offices, and authorized scopes.

Evaluation is deterministic for a fixed proposal and ballot set. The report archives eligible and participating weight, approval and rejection weight, quorum result, threshold result, veto result, and the final decision. Missing required assent, invalid voters, duplicate ballots, inactive office holders, or scope mismatch cause rejection or validation failure; they never default to approval.

Automatic ballots used by synthetic smoke runs may inspect only the linked actor's goals, memory, and perceptions. Historical capability packs may replace them with country-specific decision policies, but those policies and their hashes must enter the realization manifest.

