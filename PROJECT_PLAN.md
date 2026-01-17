# RTIG API Integration - Project Plan

## Phase 1: Python Prototype

### 1.1 Project Setup
- [ ] Initialize Python project structure
  - `src/` - Main source code
  - `tests/` - Unit and integration tests
  - `examples/` - Example scripts
- [ ] Create `pyproject.toml` with dependencies:
  - `requests` or `httpx` - HTTP client
  - `pydantic` - Data validation and models
  - `python-dotenv` - Environment configuration
  - `pytest` - Testing
- [ ] Create `.env.example` for configuration template (credentials, environment)
- [ ] Set up logging configuration

### 1.2 Authentication Module
- [ ] Implement `CNAAuthClient` class
  - Token acquisition via Basic Auth
  - Token caching with expiration tracking
  - Automatic token refresh
- [ ] Unit tests for auth module
- [ ] Manual test against pre-production endpoint

### 1.3 Appetite API Client
- [ ] Implement `AppetiteClient` class with methods:
  - `get_classifications()` - List all SIC codes
  - `get_classification(sic)` - Get specific SIC details
  - `search_classifications(query)` - Search by SIC/NAICS/description
  - `get_underwriting_questions(sic, state)` - Get UW questions for SIC
  - `get_underwriting_statements(sic)` - Get UW statements for SIC
- [ ] Create response models (Pydantic) for appetite data
- [ ] Unit tests with mocked responses
- [ ] Integration tests against pre-production

### 1.4 Request Builders
- [ ] Create base `QuoteRequest` model with common envelope structure
- [ ] Implement `BOPQuoteRequestBuilder`
  - Producer info
  - Insured/Principal info
  - Policy details (dates, state, loss history)
  - Location(s)
  - Property coverages (BPP, BLDG, deductibles)
  - Liability coverages (GENAG, EAOCC)
  - GL Classifications
  - Building/construction details
  - Underwriting question responses
- [ ] Implement `WCQuoteRequestBuilder`
  - Producer info
  - Insured/Principal info
  - Policy details
  - Location(s)
  - Rate state and class codes
  - Payroll/exposure data
  - Underwriting question responses
- [ ] Validation logic matching CNA requirements
- [ ] Unit tests using sample JSON files as reference

### 1.5 Full Quote API Client
- [ ] Implement `QuoteClient` class
  - `submit_bop_quote(request)` - Submit BOP quote
  - `submit_wc_quote(request)` - Submit WC quote
- [ ] Create response models for quote responses
  - Success response with pricing
  - Validation error response
  - Referral response
  - Rejection response
- [ ] Error handling for each response type
- [ ] Unit tests with mocked responses
- [ ] Integration tests against pre-production

### 1.6 Issue Quote API Client
- [ ] Implement `IssuanceClient` class
  - `issue_policy(quote_id, request)` - Issue/bind policy
- [ ] Create response models for issuance
- [ ] Unit tests and integration tests

### 1.7 Unified Client & CLI
- [ ] Create `CNAClient` facade combining all clients
  ```python
  client = CNAClient(environment="pre-production")

  # Check appetite
  classifications = client.appetite.search("pet store")
  questions = client.appetite.get_underwriting_questions(sic="56990_53", state="IL")

  # Submit quote
  quote = client.quotes.submit_bop_quote(request)

  # Issue policy
  policy = client.issuance.issue_policy(quote.id, issue_request)
  ```
- [ ] Create CLI tool for manual testing
  - `python -m cna_client appetite search "pet store"`
  - `python -m cna_client quote submit examples/bop_request.json`
- [ ] End-to-end test: Appetite → Quote → Issue flow

### 1.8 Documentation & Examples
- [ ] Docstrings for all public methods
- [ ] Example scripts demonstrating full workflow
- [ ] Update CLAUDE.md with Python-specific commands

---

## Phase 2: React Module

### 2.1 Architecture Decision
- [ ] Decide on backend approach:
  - **Option A**: Python FastAPI backend exposing REST endpoints (React calls Python)
  - **Option B**: Direct browser-to-CNA API calls (CORS considerations)
  - **Option C**: Node.js/Express backend (rewrite clients in TypeScript)
- [ ] Document chosen approach and rationale

### 2.2 Project Setup (assuming Option A - FastAPI backend)
- [ ] Add FastAPI to Python project
  - `fastapi` - Web framework
  - `uvicorn` - ASGI server
- [ ] Create React app (Vite + TypeScript recommended)
- [ ] Set up project structure:
  ```
  frontend/
    src/
      components/
      hooks/
      services/
      types/
      pages/
  ```
- [ ] Configure development proxy for API calls

### 2.3 Backend API Layer (FastAPI)
- [ ] Implement REST endpoints:
  - `POST /api/auth/token` - Get/refresh token (internal use)
  - `GET /api/appetite/classifications` - Search classifications
  - `GET /api/appetite/classifications/{sic}` - Get SIC details
  - `GET /api/appetite/{sic}/questions` - Get UW questions
  - `POST /api/quotes/bop` - Submit BOP quote
  - `POST /api/quotes/wc` - Submit WC quote
  - `POST /api/quotes/{id}/issue` - Issue policy
- [ ] Request/response validation with Pydantic
- [ ] Error handling middleware
- [ ] CORS configuration

### 2.4 TypeScript Types
- [ ] Generate TypeScript interfaces from Pydantic models (or manual creation)
- [ ] Types for:
  - Classification/Appetite data
  - Quote request/response
  - Issuance request/response
  - Error responses

### 2.5 React Service Layer
- [ ] Create `apiClient` with axios/fetch wrapper
- [ ] Implement service functions:
  - `appetiteService.searchClassifications()`
  - `appetiteService.getQuestions()`
  - `quoteService.submitBOPQuote()`
  - `quoteService.submitWCQuote()`
  - `issuanceService.issuePolicy()`
- [ ] Error handling and response transformation

### 2.6 Quote Flow Components
- [ ] **Step 1: Business Search**
  - SIC/NAICS search input
  - Classification results display
  - State selection
- [ ] **Step 2: Business Information**
  - Business name, address, FEIN
  - Employee counts
  - Years in business
- [ ] **Step 3: Location(s)**
  - Add/remove locations
  - Address entry with validation
  - Building details (construction, year built, sq ft)
- [ ] **Step 4: Coverages (BOP)**
  - Property limits (BPP, Building)
  - Deductible selection
  - Liability limits (GENAG, EAOCC)
  - GL classification selection
- [ ] **Step 4 Alt: Coverages (WC)**
  - Rate state selection
  - Class code and payroll entry
- [ ] **Step 5: Underwriting Questions**
  - Dynamic question rendering based on SIC
  - Yes/No responses
  - Conditional question handling
- [ ] **Step 6: Review & Submit**
  - Summary display
  - Submit quote button
- [ ] **Step 7: Quote Results**
  - Success: Display pricing, option to issue
  - Referral: Display referral message
  - Rejection: Display decline reason
  - Errors: Display validation errors

### 2.7 State Management
- [ ] Choose state approach (React Context, Zustand, or Redux Toolkit)
- [ ] Implement quote wizard state:
  - Current step
  - Form data per step
  - Validation state
  - API response state
- [ ] Persist draft quotes (localStorage or backend)

### 2.8 Form Validation
- [ ] Implement client-side validation (react-hook-form + zod recommended)
- [ ] Match CNA API validation requirements
- [ ] Display inline error messages

### 2.9 UI/UX Polish
- [ ] Loading states for API calls
- [ ] Error boundaries
- [ ] Responsive design
- [ ] Accessibility (ARIA labels, keyboard navigation)

### 2.10 Testing
- [ ] Unit tests for components (Vitest + React Testing Library)
- [ ] Integration tests for form flows
- [ ] E2E tests (Playwright or Cypress) for critical paths

### 2.11 Integration & Deployment
- [ ] Docker configuration for full stack
- [ ] Environment configuration for staging/production
- [ ] Documentation for deployment

---

## Milestones

| Milestone | Deliverable |
|-----------|-------------|
| M1 | Python auth + appetite client working against pre-prod |
| M2 | Python full quote submission working (BOP) |
| M3 | Python full quote submission working (WC) |
| M4 | Python issue quote working, full flow tested |
| M5 | FastAPI backend exposing all endpoints |
| M6 | React quote wizard UI complete |
| M7 | Full integration tested end-to-end |
| M8 | Production-ready with documentation |

---

## Risk Considerations

1. **API Access**: Ensure pre-production credentials are available for testing
2. **CORS**: If going direct-to-API from browser, may need proxy
3. **Token Management**: Bearer tokens expire (8 hours per docs) - ensure refresh logic
4. **Underwriting Questions**: Complex conditional logic - may need careful state management
5. **Response Handling**: Multiple response types (success, referral, rejection) need distinct UI flows
