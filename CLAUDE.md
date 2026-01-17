# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a prototype project for integrating with CNA Insurance's Small Business APIs (RTIG - Real-Time Insurance Gateway). The project will:
1. **Phase 1**: Build a Python prototype for API submission and testing
2. **Phase 2**: Build a React module for web application integration

Supported policy types:
- **BOP** (Business Owner Policy) - Property and liability coverage for small businesses
- **WC** (Workers Compensation) - Employee injury coverage

## API Flow

The integration follows a three-step sequential flow:

```
1. Appetite API (GET)     →  Check eligibility, get SIC classifications, UW questions
2. Full Quote API (POST)  →  Submit quote request, receive pricing
3. Issue Quote API (POST) →  Issue/bind the policy
```

## Authentication

All APIs use OKTA Bearer token authentication:

```
POST {base_url}/security/external-token/small-business
Authorization: Basic {base64(username:password)}

Response: { "access_token": "...", "token_type": "Bearer", "expires_in": 28800 }
```

## API Endpoints

### Environment Base URLs
- **Pre-production**: `https://drt-apis.cna.com`
- **Production**: `https://apis.cna.com`

### Appetite API (GET)
Used to check eligibility and retrieve underwriting requirements before quoting.

| Endpoint | Purpose |
|----------|---------|
| `/underwriting/small-business/appetite/classifications` | List all SIC classifications |
| `/underwriting/small-business/appetite/classifications/{sic}` | Get specific SIC details |
| `/underwriting/small-business/appetite/classifications/search?sic={query}` | Search by SIC code/description |
| `/underwriting/small-business/appetite/{sic}/underwriting-questions` | Get required UW questions for SIC |
| `/underwriting/small-business/appetite/{sic}/underwriting-statements` | Get required UW statements for SIC |

Common query parameters: `stAbbrn` (state), `includeUWQuestions`, `restrictAppetiteToQuoteAdvantage`, `uwInfoFlag`

### Full Quote API (POST)
Submit quote requests for BOP or WC policies.

```
POST /policy/small-business/quotes
Headers:
  Authorization: Bearer {token}
  Content-Type: application/json
  branch-producer-cd: {branch_code}{producer_code}  (e.g., "010000000")
```

### Issue Quote API (POST)
Issue/bind a quoted policy.

```
POST /policy/small-business/quotes/options/issue-policy
Headers:
  Authorization: Bearer {token}
  Content-Type: application/json
  branch-producer-cd: {branch_code}{producer_code}
  AgentID: {agent_id}
```

## Request Structure

Both BOP and WC requests share a common envelope:

```json
{
  "SignonRq": {
    "SignonPswd": { "CustId": { "CustLoginId": "..." } },
    "ClientApp": { "Org": "...", "Name": "...", "Version": "..." }
  },
  "InsuranceSvcRq": [{
    "BOPPolicyQuoteInqRq": [{ ... }]  // For BOP
    // OR
    "WorkCompPolicyQuoteInqRq": [{ ... }]  // For WC
  }]
}
```

### Key Request Components
- **Producer**: Branch code, contract number
- **InsuredOrPrincipal**: Business name, address, FEIN, SIC code, employee counts
- **CommlPolicy**: Effective/expiration dates, controlling state, loss history
- **Location**: Physical locations with addresses
- **BOPLineBusiness** or **WorkCompLineBusiness**: Line-specific coverages and classifications
- **com.cna_QuestionAnswer**: Underwriting question responses (required for binding)

## Sample Request Files

Located in `./referenceMaterial/`:

| File | Description |
|------|-------------|
| `a.BOP Sample Success Request.json` | Valid BOP submission |
| `b.BOP Sample Invalid Data Error Request.json` | BOP with validation errors |
| `c.BOP Sample Missing Data Error Request.json` | BOP with missing required fields |
| `d.BOP Sample Referral Request.json` | BOP that triggers underwriting referral |
| `e.BOP Sample Rejection Request.json` | BOP that gets declined |
| `f. BOP Sample Multiple Location Success Request.json` | Multi-location BOP |
| `g.WC Sample Success Request.json` | Valid Workers Comp submission |
| `h-l.WC Sample *.json` | Various WC scenarios |

## Reference Documentation

Located in `./referenceMaterial/`:

- **API Testing Instructions PDFs**: Step-by-step Postman guides for each API
- **Issue Quote API Request and Response Mapping Document.xlsx**: Field-level mappings
- **BOP/WC Eligibility Questions.xlsx**: Required underwriting questions by classification
- **BOP/WC Underwriting Statements.xlsx**: Required attestations
- **BOP Property Deductibles.xlsx**: Available deductible options
- **BOP Dynamic Exposures.xlsx**: Exposure basis codes
- **Code List Report.xlsx**: Valid values for coded fields

## Key Data Patterns

### SIC Codes
Format: `{sic_code}_{suffix}` (e.g., "56990_53" for retail clothing)

### Coverage Codes (BOP)
- `BPP`: Business Personal Property
- `BLDG`: Building coverage
- `GENAG`: General Aggregate liability
- `EAOCC`: Each Occurrence liability
- `WH`: Wind/Hail
- `GLASS`: Glass coverage

### Construction Codes
- `F`: Frame
- `JM`: Joisted Masonry
- `NC`: Non-Combustible
- `MNC`: Modified Non-Combustible
- `FR`: Fire Resistive

### Underwriting Questions
Questions use codes like `UWSTMT` (general statement), `WORK21352`, etc. Responses are `YES`/`NO` via `YesNoCd` field.

## Development

### Setup
```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Configure credentials
cp .env.example .env
# Edit .env with your CNA credentials
```

### Commands
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_auth.py

# Run tests with coverage
pytest --cov=cna_client

# Run linter
ruff check src/

# Run type checker
mypy src/

# Test authentication (requires .env with credentials)
python examples/test_auth.py
```

### Project Structure
```
src/cna_client/
├── __init__.py          # Package exports
├── appetite.py          # AppetiteClient - eligibility & classifications
├── auth.py              # CNAAuthClient - token management
├── client.py            # CNAClient - unified facade
├── config.py            # CNAConfig - environment/credentials
├── exceptions.py        # Custom exceptions
├── issuance.py          # IssuanceClient - policy binding
├── logging.py           # Logging configuration
├── quotes.py            # QuoteClient - quote submission
├── builders/
│   ├── __init__.py      # Builder exports
│   ├── bop.py           # BOPQuoteRequestBuilder
│   └── wc.py            # WCQuoteRequestBuilder
└── models/
    ├── __init__.py      # Model exports
    ├── appetite.py      # Appetite API response models
    ├── common.py        # Shared request models (Address, etc.)
    ├── bop.py           # BOP-specific models
    ├── wc.py            # WC-specific models
    ├── quote.py         # Quote request envelope models
    ├── issuance.py      # Issuance response models
    └── response.py      # Quote response models

tests/
├── conftest.py          # Shared fixtures
├── test_appetite.py     # Appetite client tests
├── test_auth.py         # Auth module tests
├── test_builders.py     # Request builder tests
├── test_config.py       # Config module tests
├── test_issuance.py     # Issuance client tests
└── test_quotes.py       # Quote client tests

examples/
├── build_bop_request.py   # BOP request builder example
├── build_wc_request.py    # WC request builder example
├── issue_policy.py        # Policy issuance example
├── submit_bop_quote.py    # BOP quote submission example
├── submit_wc_quote.py     # WC quote submission example
├── test_appetite.py       # Appetite API example
├── test_auth.py           # Authentication example
└── unified_client_demo.py # CNAClient facade example
```

### Client Usage
```python
from cna_client import CNAClient

# Using the unified client (recommended)
with CNAClient.from_env() as client:
    # Search classifications
    results = client.appetite.search_classifications("pet store", state="IL")

    # Get underwriting questions
    questions = client.appetite.get_underwriting_questions("56990_53", state="IL")

    # Get underwriting statements
    statements = client.appetite.get_underwriting_statements("56990_53")
```

### Building Quote Requests
```python
from datetime import date
from cna_client import BOPQuoteRequestBuilder, WCQuoteRequestBuilder

# BOP Quote Request
bop_request = (
    BOPQuoteRequestBuilder()
    .set_business_info("Pet Store", "123456789", "56990_53")
    .set_mailing_address("123 Main St", "Chicago", "IL", "60601")
    .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
    .add_location("L1", "123 Main St", "Chicago", "IL", "60601",
                  construction_code="JM", year_built=2010, square_feet=5000,
                  bpp_limit=100000, gl_class_code="56319E", gl_exposure=500000)
    .set_liability_limits(general_aggregate=2000000, per_occurrence=1000000)
    .add_question_answer("UWSTMT", "YES")
    .build()
)

# WC Quote Request
wc_request = (
    WCQuoteRequestBuilder()
    .set_business_info("Landscaping Co", "987654321", "07821_51")
    .set_mailing_address("456 Oak Ave", "Los Angeles", "CA", "90001")
    .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
    .add_location("L1", "456 Oak Ave", "Los Angeles", "CA", "90001")
    .add_classification("CA", "0042", payroll=200000, location_ref="L1")
    .add_question_answer("UWSTMT", "YES")
    .build()
)

# Convert to API-ready dict
api_data = bop_request.to_api_dict()
```

### Submitting Quotes
```python
from cna_client import CNAClient, BOPQuoteRequestBuilder

# Build and submit a quote
with CNAClient.from_env() as client:
    request = (
        BOPQuoteRequestBuilder()
        .set_client_info("QATEST", "API", "Full Quote")
        .set_business_info("Pet Store", "123456789", "56990_53")
        # ... configure request
        .build()
    )

    # Submit the quote
    response = client.quotes.submit_quote(request)

    # Handle different response types
    if response.is_success:
        print(f"Quote #{response.quote_number}: ${response.total_premium}")
    elif response.is_referral:
        print(f"Referred: {response.get_referral_messages()}")
    elif response.is_rejection:
        print(f"Rejected: {response.get_rejection_messages()}")
```

### Quote Response Handling
The `QuoteResponse` object provides a unified interface for all response types:

```python
# Response status properties
response.is_success      # Quote was priced successfully
response.is_referral     # Quote needs underwriter review
response.is_rejection    # Quote was declined
response.is_error        # Validation or API error

# Success fields
response.quote_number    # Quote reference number
response.policy_number   # Policy number (if issued)
response.total_premium   # Premium amount
response.effective_date  # Policy effective date
response.expiration_date # Policy expiration date

# Get messages for referral/rejection/error
response.get_referral_messages()   # List of referral reasons
response.get_rejection_messages()  # List of rejection reasons
response.get_error_messages()      # List of validation errors
```

### Exception-Based Flow Control
For applications that prefer exception-based flow control:

```python
from cna_client import CNAReferralError, CNARejectionError, CNAValidationError

try:
    response = client.quotes.submit_quote(
        request,
        raise_on_referral=True,
        raise_on_rejection=True,
    )
    # Success path
    print(f"Premium: ${response.total_premium}")

except CNAValidationError as e:
    # Request has invalid data
    print(f"Validation error: {e}")

except CNAReferralError as e:
    # Quote requires underwriter review
    print(f"Referral: {e}")

except CNARejectionError as e:
    # Quote was declined
    print(f"Rejected: {e}")
```

### Issuing Policies
After receiving a successful quote, you can issue/bind the policy:

```python
from cna_client import CNAClient, BOPQuoteRequestBuilder

with CNAClient.from_env() as client:
    # Build and submit quote first
    request = BOPQuoteRequestBuilder()...build()
    quote_response = client.quotes.submit_quote(request)

    if quote_response.is_success:
        # Issue the policy
        issuance_response = client.issuance.issue_policy(
            request=request,
            branch_code="010",
            agent_id="123456",
        )

        if issuance_response.is_success:
            print(f"Policy #{issuance_response.policy_number} issued!")
            print(f"Premium: ${issuance_response.total_premium}")
```

### Issuance Response Handling
The `IssuanceResponse` object provides status and policy information:

```python
# Response status properties
response.is_success      # Policy was issued successfully
response.is_pending      # Policy issuance is in progress
response.is_error        # Issuance failed

# Policy fields
response.policy_number   # Issued policy number
response.quote_number    # Original quote number
response.total_premium   # Final premium amount
response.effective_date  # Policy effective date
response.expiration_date # Policy expiration date
response.policy_status   # Status code (e.g., "Issued")

# Status messages
response.message_status_code  # API status code
response.message_status_desc  # Status description

# Error handling
response.get_error_messages()  # List of validation/error messages
```

The issuance flow:
1. Submit a quote using `QuoteClient.submit_quote()`
2. Verify the quote is successful (not referred or rejected)
3. Issue the policy using `IssuanceClient.issue_policy()`
4. The API converts `*PolicyQuoteInqRq` to `*PolicyAddRq` automatically
