# CNA Insurance API Client

Python client library for the CNA Insurance Small Business APIs (RTIG - Real-Time Insurance Gateway).

## Installation

```bash
pip install -e .
```

For development:
```bash
pip install -e ".[dev]"
```

## Quick Start

```python
from cna_client import CNAClient, BOPQuoteRequestBuilder

# Use environment variables for configuration
with CNAClient.from_env() as client:
    # Check appetite
    results = client.appetite.search_classifications("pet store", state="IL")

    # Build and submit a quote
    request = (
        BOPQuoteRequestBuilder()
        .set_business_info("Pet Supply Emporium", "123456789", "56990_53")
        .set_mailing_address("123 Main St", "Chicago", "IL", "60601")
        # ... additional configuration
        .build()
    )

    response = client.quotes.submit_quote(request)
    if response.is_success:
        print(f"Quote #{response.quote_number}: ${response.total_premium}")
```

## Configuration

Create a `.env` file with your CNA API credentials:

```
CNA_CLIENT_ID=your_client_id
CNA_CLIENT_SECRET=your_client_secret
CNA_ENVIRONMENT=pre-production
```

## License

MIT
