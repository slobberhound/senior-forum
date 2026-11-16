# Data Provider Plugin Implementation Investigation

This document investigates how the backend of the data provider plugin will work. The data provider
plugin takes the first post of a thread, uses an LLM model to determine a search through our database and outputs a suggestions box underneath the post detailing related providers and services that match the needs of the post.

## Pipeline

1. Use the first post of a thread, scrubbed to remove any names, phone numbers, or address
2. The model is given this scrubbed post and returns a structured search
3. We geocode the location to a general city or county level
4. Search using filters on category, geography, and any other information given
5. A scoring function ranks the results into a chosen number of listings
6. Fields are displayed with en explanation of why a listing appeared 

## The Model

In this architecture the model turns a post into a structured search and does not touch the data itself. This prevents the LLM from outputting incorrect or misleading data or being manipulated by malicious users. Since we are only outputting structured provider information instead of summarizing or giving advice, the LLM has no need to touch the data after a search of the database.

- The model has no database access or credentials. It simply takes in a sanitized post and returns JSON
- Output is validated against a schema of the database. Categories and constraints must come from fixed lists, missing from a fixed set of field names, and location must geocode successfully. Anything else is rejected.
- Categories come from the database’s Category taxonomy.
- A post that tries to manipulate the model can at worst cause a poor match. It cannot make the box show an invented phone number, address, or claim.
- Model choice follows the existing LLM investigation. This architecture doesn’t depend on which model is chosen.

## The Database

The data lives in a Django directory app on PostGIS and pgvector. The hierarchy is Organization, then Facility, then Service. A Service is the unit we suggest.

Eligible records must meet all of these conditions
- Active status in the database.
- a verified date within the cutoff range. This the last_verified_at date within the database.
- A confidence score above a decided threshold (confidence_score)
- Not linked to a practitioner record but a facility record

Excluded data
- Individual practitioner listings, recommending a specific doctor or official has endorsement and privacy implications
- Meta data about the source

## Searching

- Location: The post’s location is geocoded to a point at city, ZIP, or county level. A service without its own area falls back to its facility’s area. A default radius for services with no area at all needs to be decided
- Category: Filter on the services category based on a pre-compiled list.
- Constraints: Can be normalized into structured tags but for now act as a rankings boost or a text match
- Ranking: Category match, embedding similarity between the post and the service’s description vector, verification recency, and confidence. The similarity is calculated in our code or the database, not by the language model. We could use an LLM to rank results but similar or equal methods already exist using the database or our code.
- Staleness: Cutoffs may vary by the category’s volatility class, with shorter limits for fast-changing categories.

## Output

The box will show
- Name 
- Service description 
- Facility location
- Phone Number
- Website
- Cost, eligibility, hours, languages
- Verification and reason for the match

## Architecture Information

- This plugin calls a read-only search endpoint form the database so it cannot edit or modify information and can use the database features that are not in misago such as pgvector.
- The plugin stores suggestions for each thread, outdated information reports, and helpful votes. This avoids recalculating suggestions as well as store important meta data.
- Generation runs in the background and cannot break a page.
- The plugin remembers if a user turns this functionality off. 

## Safety and Privacy

- Stay silent when unsure: Weak matches or stale data is not displayed.
- Certain post types are not displayed such as emergencies, potential abuse, or grief.
- Ensure to scrub posts of sensitive personal information before sending to an LLM.
- Location stays at city or county level.
- No medical, legal, or financial advice.
- Implement rate limiting, API keys in .env files and logs of what was suggested and why

## Information needed

- Access the database via API or database level? This depends on who or how the database is maintained.
- Rate limiting information. This will likely match our other plugins that utilize an LLM.
