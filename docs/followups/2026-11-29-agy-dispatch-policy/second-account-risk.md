# Signing agy into a second family account: the risk to the main Google account (2026-11-29)

Follow-up to the [decision record](../2026-11-29-agy-dispatch-policy.md). The conclusion below passed four `/vet` rounds (Codex, Agy, and Grok; round 4 all PASS). Context: the decision record (committed as `6ae4e74`) records that `/vet` and `prun` drive headless agy (stream-json) from Claude Code on a consumer sign-in, that Google's #1493 reply says this is not permitted on consumer OAuth, and that the maintainer keeps the setup unless Google gives explicit notice.

## Update (2026-11-30)

Google's revised Antigravity terms, section 6, permit calling the unmodified agy CLI in headless mode as a tool or subagent from another harness, and state that a violation "may result in suspension of your Antigravity access with an appeal path for re-enablement. This will have no impact on your broader Google account." Conclusion 1 no longer holds, since the use is now permitted on either account, and the question of the main account's Gmail and Drive is answered by the terms themselves. The family-group reports, the shared quota, and the absence of any reason to move agy to the second account still stand. See the [decision record's update](../2026-11-29-agy-dispatch-policy.md#update-2026-11-30-googles-revised-terms-permit-this-use).

## Setup and proposal

- The main Google account is the family manager. It pays for Google AI Ultra and shares it with the family group. agy on this Mac is signed in with the main account, which has carried the dispatched traffic so far.
- The maintainer's second account is already a member of that family group.
- The proposal (raised in the same session as a low-cost hedge): sign agy out of the main account and into the second account, so that the dispatched `/vet` and `prun` traffic runs on the second account through the family-shared Ultra, while Ultra stays on the main account.
- The maintainer's question: does this lower the risk that the main account is banned, and does Google penalize a whole family group for one member's violation?

## Conclusion

1. **It does not make the use permitted (superseded on 2026-11-30; see Update).** #1493 prohibits the pattern (another agent generating prompts and driving `agy -p`) on consumer OAuth with no single-account or personal carve-out. Which account carries it does not change that.
2. **The evidence does not show that the switch protects the main account.**
   - The second account sits in the main account's family group. In 2026-11, several users report Antigravity suspensions spreading across a family group, including to the family manager and to members who, the posters say, ran no flagged tool (E3). In `t/202908`, after the poster's own account was suspended, they say they could still access Antigravity through other family members' accounts, and that every account in the family group has since lost access; the post does not say what ran on those accounts, and the first account was already suspended, unlike this proposal. These reports show a shared outcome more clearly than a shared trigger. Forum replies, one of them Google-titled, give per-account appeal steps and neither confirm nor deny a family link.
   - A full Google Account disable (Gmail, Drive, and the rest) is already within Google's written terms on a single account: the Terms of Service and the disabled-accounts page allow it for breaking service-specific terms, and the Antigravity FAQ says third-party access "can result in suspension or termination of your account" (E1, E2). Google permits ordinary use of multiple accounts and prohibits creating or using multiple accounts to break its policies (E2). The second account already exists, but continuing the same prohibited dispatch on it after using the main account could fall under the use provision. That application is an inference: the Google-titled forum reply on switching family accounts inside Antigravity addresses ordinary use, #1493 and the FAQ name automated rotation rather than a manual sign-in, and Google gives no indication of how this switch would affect enforcement against the main account (E2, E4). Two reports describe a full Google Account disable with a multi-account notice after Antigravity use (E3): one poster used Antigravity "including automated requests", mentions no second account, and does not know the cause; the other ran `agy` on a secondary Ultra account across three of their own cloud servers. Neither shows that holding a second account caused the disable. On 2026-11-29, Google employees posted that an Antigravity Terms action disables Antigravity only and does not ban the Google Account (E5). Those posts do not say whether a family group shares a service suspension, so they do not show that the switch protects the main account's Antigravity access.
   - So the switch moves future traffic off the main account, which helps only if enforcement stays on the account that sent it, and the family-group reports describe suspensions reaching other accounts in the group. The evidence cannot say whether the switch raises or lowers the main account's overall risk.
3. **Family-wide penalties.** No Google policy or help page found says that one member's violation penalizes other members. User reports from 2026-05 and 2026-11 describe that happening to Antigravity access (E3): several posters report losing Antigravity across their family, including a manager who reportedly never used the CLI. Five November posts (`t/201692`, `t/202487`, `t/202508`, `t/203170`, `t/205895`) quote the Antigravity service message ("This service has been disabled in this account for violation of Terms of Service"); `t/202908` and `t/202989` describe Antigravity suspensions without quoting it, and the May post describes a developer-tool lockout. None says that another member lost Gmail, Drive, or their Google Account. For these service suspensions, affected accounts appeal one by one; one poster was restored after 66 hours, and another reports a family member already reinstated. Google-titled forum replies add that each account gets a single appeal and that a repeat violation after reinstatement is permanent. A separate consequence is documented: Google Play's terms say that if Google disables a Play family manager's account, members may lose access to family subscriptions (E2). Whether this Ultra subscription would stop is uncertain.
4. **No extra quota.** Google One help and a collaborator reply on #1538 state that a family group draws on one shared Antigravity quota and AI credit pool (E4). The second account would use the same pool the main account uses now.
5. **What would lower the risk.** The route Google permits for a personal harness is a Gemini API key (#1411, #1493), Vertex AI (#1411), or Google Cloud Application Default Credentials (#1493). That is the only option found that removes the consumer-OAuth exposure rather than moving it. The maintainer has decided not to change the setup without notice from Google.

## Status (2026-11-29)

agy remained signed in with the main account. The maintainer had added the second account to the family group and asked whether it could stay unused or should be removed; this note records no change to the agy sign-in or to the family membership.

## Evidence

### E1. Antigravity terms and FAQ

- Additional Terms (`https://antigravity.google/terms`, fetched 2026-11-29), verbatim: "Using third party software, tools, or services to access the Service (e.g. using OpenClaw with Antigravity OAuth) is a breach of this Agreement. Such actions may be grounds for suspension or termination of your Antigravity and/or Gemini CLI accounts." The page says the Google Terms of Service also govern use.
- FAQ (`https://antigravity.google/docs/faq`), verbatim: "Using third-party software, tools, or services to access Antigravity is a violation of our Terms of Service ... Such actions can result in suspension or termination of your account." The same FAQ says wrapping agy or "automating account rotation" is not supported under consumer plans.

### E2. Google account-level policy

- Google Terms of Service (`https://policies.google.com/terms`, effective July 30, 2026): "Without limiting any of our other rights, Google may suspend or terminate your access to the services or delete your Google Account if any of these things happen: you materially or repeatedly breach these terms, service-specific additional terms, or policies ...".
- Disabled-accounts help (`https://support.google.com/accounts/answer/40695`). Under "Breaking product policies": if someone does not follow a service's own terms, "we might stop that person from either: Using just that service; Signing in to any Google services". Under "Use of multiple accounts for abuse": "Don't create or use multiple accounts to break Google's policies. Don't use programs (called bots) to create fake accounts. Google automatically detects and disables accounts made for abuse. Many people have more than one Google Account, like a personal account and a work account. Uses like that are fine." A disabled account cannot sign in to Google services.
- Google Play Terms of Service (`https://play.google.com/intl/en_us/about/play-terms/index.html`): "If you are the family manager of a family on Google Play and Google disables access to your account, your family members may lose access to family features requiring a family group, such as a family payment method, family subscriptions, or Content shared by family members."

### E3. Reported enforcement (Google AI Developers Forum, user posts; unverified)

Family groups:

- `discuss.ai.google.dev/t/145005` (2026-05-16): an AI Pro user reports a developer-tool lockout after an automated agent loop and "a cascading ban on my family members' accounts sharing the same family plan and network environment". No reply.
- `t/201692` (2026-11-17): an Ultra subscriber reports a 403 suspension on their account "as well as my Google One Family Group members", and says neither they nor those members used third-party proxies, wrappers, or automated scripts. A reply titled Regular assumes the poster had stopped using 9router; the same sentence appears on unrelated threads, so it does not establish the cause.
- `t/202487` (2026-11-19): the accounts of family members on one home network (the post does not mention a Google One family group) all disabled in Antigravity; a Google-titled reply gives appeal steps "for personal and family accounts".
- `t/202508` (2026-11-19): a poster "collaterally affected by another member in my former Google One family group" dissolved the group and was restored 66 hours after appealing; a Google-titled reply states the single-appeal and permanent-on-repeat rules.
- `t/202908` (2026-11-20): flagged for third-party tool use; "Previously, I could still access Antigravity through other family members' accounts, but now every account in my family group has also lost access."
- `t/202989` (2026-11-20): after one member used 9Router through Antigravity OAuth, the member's account, the family manager's account, and other members' accounts were suspended; the reply tells each account to appeal.
- `t/203170` (2026-11-20): all four accounts in an AI Pro family group, including an administrator who "has never launched agy", suspended from Antigravity.
- `t/205895` (2026-11-26): an Ultra manager's Antigravity access disabled as "a collateral cascade suspension triggered by an adult family member's account"; another affected member already reinstated.

Full-account disables with the multi-account notice:

- `t/182249` (2026-09-10): a personal account "disabled in full, including Gmail, Drive, Photos, Wallet and Play"; notice: "It looks like this account was created or used with multiple other accounts to violate Google's policies. The account might have been created by a computer program or bot." The poster had used Antigravity "including automated requests", mentions no second account, and does not know the cause.
- `t/205010` (2026-11-25): a secondary account with Ultra, after running `agy` on three of the poster's own cloud servers, disabled on 2026-11-24 with a notice of the same kind, not the same text: "This account appears to have been created or used with multiple other accounts, which violates Google's policies. This account may have been created by a computer program or bot." The standard appeal was approved the next day; at the last update (2026-11-26), sign-in was still blocked by an SMS verification cooldown.

Other:

- `t/128442` (2026-03-04): Antigravity banned on two accounts of one person after a Chrome payment for one was processed under the other; email, Google One, and AI Studio keys kept working, and the poster reported access restored the same day.
- `google-antigravity/antigravity-cli#1597` (2026-11-17): "This service has been disabled in this account for violation of Terms of Service" after using a custom agent; a collaborator replied with the appeal form, which covers Antigravity, Gemini CLI, and Gemini Code Assist.

### E4. Family quota and sharing

- Google One help, "Start or stop sharing with your family" (`https://support.google.com/googleone/answer/9004015`): "Important: For some products like Google Flow and Google Antigravity, usage limits are shared by the entire family group rather than each member having their own separate limit."
- `google-antigravity/antigravity-cli#1538`, `chandrashakherkamasani` (COLLABORATOR, 2026-11-13): members of a Pro or Ultra family plan "draw from a single shared Antigravity quota and AI credit pool rather than separate per-member quotas."
- `discuss.ai.google.dev/t/130034`, Google-titled reply (2026-03-20): "You can switch between different family accounts within the Antigravity interface to use their respective Individual Quotas and AI Credits." Its statement that each adult member had independent limits is superseded by the two sources above.
- Google One help (`https://support.google.com/googleone/answer/16286513`): members of an Ultra family group "can enjoy select AI benefits and features at no extra cost".

### E5. Google employees' posts on X, 2026-11-29 (personal accounts; fetched through the public embed endpoint)

- Logan Kilpatrick (`@OfficialLoganK`, post 2127067873839628607, 15:51 UTC): "your Google account will not be banned for using Antigravity, I promise". Post 2127068785182212333 (15:54 UTC): "This is just about misuse of Antigravity, nothing to do with a Google account being banned since antigravity doesn't trigger any automated Google account enforcement".
- Rody Davis (`@rodydavis`, Staff DevRel for Antigravity, post 2127074812610970086, 16:18 UTC): "We take a lot of steps to protect your Google account and using Antigravity against TOS will not result in a ban and just disable access just for Antigravity. We have an appeal process and will work with anyone where the account was banned wrongly from Antigravity usage. This should not happen and we take it very seriously."
- Varun Mohan (`@_mohansolo`, post 2127065492393431175, 15:41 UTC), on a widely shared full-account ban: "the account ban was related to account inactivity and trial activation after a long time and not Antigravity usage."

## Limits

- No published Google rule was found on how Antigravity enforcement detects traffic, whether it links accounts, or whether a restriction extends across a family group. The E5 posts say Antigravity enforcement stops at the Antigravity service; they are employees' posts, not a terms amendment, the FAQ still says third-party access can result in suspension or termination of "your account", and none mentions family groups. Every enforcement report in E3 is a user's account, unverified, and the forum sample is biased toward people who were suspended.
- Nothing here measures risk; the conclusion compares what the written policies allow and what users report.
