Application Programming Interface (API) connection instructions
A. Test Harness
To execute API testing, you will be using a test harness application of your choice. This
document includes detailed instructions using “Postman” as an example.
If you are not using Postman, you will need to apply these steps in a manner that may be
unique to your application of choice.
To install Postman: Visit https://www.getpostman.com/downloads/
B. API - Appetite
To retrieve appetite related information from CNA’s Appetite APIs, you will need to execute the
2 steps below sequentially.
Pages 2-6 provide detailed instructions along with screen shot examples.
Step 1: Generate OKTA Access Token
 Retrieve an active Bearer Token from our external token endpoint
Step 2: Use the Access Token to Send an Appetite Request
 Paste the Bearer token into the Authorization field
 Add required header “branch-producer-cd”
 If required, place your appetite path variables into the url
 Place your Appetite request parameters into the params
 Send your request and wait for a response from CNA ‘s services
C. CNA Endpoints referenced in this document:
Retrieve OKTA access token (pre-production)
https://drt-apis.cna.com/security/external-token/small-business
Retrieve Appetite (pre-production):
 https://drt-apis.cna.com/underwriting/small-business/appetite/classifications
 https://drt-apis.cna.com/underwriting/small-business/appetite/classifications/{sic}
 https://drt-apis.cna.com/underwriting/small-business/appetite/classifications/search
 https://drt-apis.cna.com/underwriting/small-business/appetite/{sic}/underwriting-questions
 https://drt-apis.cna.com/underwriting/small-business/appetite/{sic}/underwriting-statements
D. Detailed Instructions:
Step 1: Generate OKTA Access Token
Name OKTA Access Token
Method Type POST
TESTING OKTA URL https://drt-apis.cna.com/security/external-token/small-business
1) Open Postman (or test harness application of your choice) and use an untitled request pane as
shown below
2) Enter the following details:
Method : POST
Request URL : https://drt-apis.cna.com/security/external-token/small-business
3) Find the Authorization section and enter the following information
Type : Basic Auth
User Name : User Name provided to you by CNA
Password : Password provided to you by CNA
See the screen shot below.
4) Click on Preview Request - it will generate the header information as shown below
5) Finally, click on SEND button to generate the access token as shown below.
6) You will need this Bearer Token in Step 2
Step 2: Generate an Appetite Request
1) In the postman window click on + sign to create a new request.
2) In the new request:
 Select method type as GET
https://drt-apis.cna.com/underwriting/small-business/appetite/classifications/search
 Click on Headers section and add Authorization as “Bearer <paste access-token-
generated-from-previous-step>”
A sample bearer token string as shown below:
Bearer
eyJraWQiOiI0ZE96bEdPbGkwSEV4b0FsMEVhUU1WM2ZTb0dUd3NQbm1WQ1lRbTVnRkhNIiwiYWxnIjoiUlMyNTYi
fQ.eyJ2ZXIiOjEsImp0aSI6IkFULkFTQW1Ddkc4SWpTY1NlbVFGUXZQcXdLaGdKel9GeEozWVlIMDFsNFJjd1UiLCJ
pc3MiOiJodHRwczovL2NuYXByZXZpZXctZXh0ZXJuYWwub2t0YS5jb20vb2F1dGgyL2F1czFremQ0amI1MWlkWVpy
Mjk3IiwiYXVkIjoiYXBpOi8vY25hYyIsImlhdCI6MTU3MzQ0MTYwNywiZXhwIjoxNTczNDcwNDA3LCJjaWQiOiIwb2Exa
Ww3YWM3cFBXeHlidzI5NyIsInVpZCI6IjAwdTFub3l0N2hnZ2JGRElVMjk3Iiwic2NwIjpbIm9wZW5pZCJdLCJzdWIiOiJ
URVNURzJAY25hLmNvbSIsIkZpcnN0QW5kTGFzdE5hbWUiOiJHT09HTEUgVEVTVCJ9.R6mQmuHrjz-
LyltchkoHEgI_KrL_wrDOP1lcBUdV79w7ZPwiCtk_T8GPHX0CU-
fnFp_mzZ60JUriZLyL71lsLsY3Z25gcWIe_3FThV4pMbE6aFhg8G0nxa2DL70fFsM17rrI75ybm7D4TsutxjXbXd3CHwf
KNP_tJV_haPvo2yNJ1sUxX-xJ9JjKpktee38XEYINLaSMUx6HjtyyywVqKFCN8IhsyNwg20vVW6h-
YqZV_8VZ_LV0VsE_W9k7duKx1u1cxSjZ-kP9AfZlpwRD3nYG9Jmew-
9uLYGA0B9EFAJ48pC1Sb64HFgJ_z7OvZzM56TUVbSub9pQ_4otofjAVw
 Add another header by the name “branch-producer-cd” as shown below. The value is a
combination of branch code and the producer code. For testing we may use the value
“010000000”
 Click on Params section, type in query request parameters in KEY/VALUE space
 PASTE an APPETITE URL in the entry field as shown below with the available parameters
for each Appetite URL:
o https://drt-apis.cna.com/underwriting/small-business/appetite/classifications
 restrictAppetiteToQuoteAdvantage – Optional, Boolean
 Acceptable values if included – true, false
 stAbbrn – Optional, String
 Acceptable values if included – a single abbreviated value of state. For
example, IL
 Note: includeUWQuestions and uwInfoFlag are no longer enabled on this URL due to
payload size constraints
o https://drt-apis.cna.com/underwriting/small-business/appetite/classifications/{sic}
 includeUWQuestions – Optional, Boolean
 Acceptable values if included – true, false
 Note: Additional details on the structure of the response for underwriting
questions when includeUWQuestions = ‘true’ can be found below
 restrictAppetiteToQuoteAdvantage – Optional, Boolean
 Acceptable values if included – true, false
 uwInfoFlag – Optional, Boolean
 Acceptable values if included – true, false
 sic – Required, String
 Acceptable values – sic code
 stAbbrn – Optional, String
 Acceptable values if included – a single abbreviated value of state. For
example, IL
o https://drt-apis.cna.com/underwriting/small-business/appetite/classifications/search
 includeUWQuestions – Optional, Boolean
 Acceptable values if included – true, false
 Note: Additional details on the structure of the response for underwriting
questions when includeUWQuestions = ‘true’ can be found below
 restrictAppetiteToQuoteAdvantage – Optional, Boolean
 Acceptable values if included – true, false
 uwInfoFlag – Optional, Boolean
 Acceptable values if included – true, false
 naicsCd*
– Optional, String
 Acceptable values if included – naics code or description
 sic*
– Optional, String
 Acceptable values if included – sic code or description
 stAbbrn – Optional, String
 Acceptable values if included – a single abbreviated value of state. For
example, IL
* naicsCd or sic is required for searching
o https://drt-apis.cna.com/underwriting/small-business/appetite/{sic}/underwriting-questions
 isQuoteAdvantageChannel – Optional, Boolean
 Acceptable values if included – true, false
 onlyReferQuestions – Optional, Boolean
 Acceptable values if included – true, false
 sic – Required, String
 Acceptable values – sic code
 stAbbrn – Optional, String
 Acceptable values if included – a single abbreviated value of state. For
example, IL
Note:
The Appetite response to the underwriting-questions includes a field:
com.cna_NextLevelQuestionCd which is inside the structure of the existing field,
com.cna_ResponseAction
This field com.cna_NextLevelQuestionCd displays the list of “multi-level” questions that are
required for a successful transaction. This field is introduced for scenarios when a response
action to a specific question is dependent on combined responses to an additional set of
questions.
For example, when the response to the question code WORK21441 = ‘No’, then the second
level of questions, consisting of question codes WORK21442 and WORK21443 need to be
answered. A decision on whether the quoting is successful is dependent on combined
responses to both of these second level questions.
The field com.cna_ConditionalQuestionCd will display the next question that needs to be
answered.
For example:
Case 1: When the response to the question code WORK21442 = ‘Yes’, then the conditional
question would be WORK21443 (which is still in the same level) and the next level questions are
(WORK21444 - WORK21451).
Case 2: When the response to the question code WORK21443 = ‘Yes’, then the conditional
question would be WORK21444 (which is in the next level) and the next level questions are
(WORK21444 - WORK21451).
o https://drt-apis.cna.com/underwriting/small-business/appetite/{sic}/underwriting-
statements
 sic – Required, String
 Acceptable values – sic code
 If a request requires a path variable, add the path variable to the URL like so:
 Below are the available path variables for each Appetite URL:
o https://drt-apis.cna.com/underwriting/small-business/appetite/classifications
o https://drt-apis.cna.com/underwriting/small-business/appetite/classifications/{sic}
 sic – Required, String
 Acceptable values – sic code
o https://drt-apis.cna.com/underwriting/small-business/appetite/classifications/search
o https://drt-apis.cna.com/underwriting/small-business/appetite/{sic}/underwriting-questions
 sic – Required, String
 Acceptable values – sic code
o https://drt-apis.cna.com/underwriting/small-business/appetite/{sic}/underwriting-
statements
 sic – Required, String
 Acceptable values – sic code
3) Click the SEND button and a response will generate in the Response pane.
Repeat the above steps as necessary until you are ready for Production. At that time, production
endpoints and unique credentials will be provided to you.