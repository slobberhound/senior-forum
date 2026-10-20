| Database | Purpose | Cost | Link |
| -- | -- | -- | -- |
| Ageline (Full-Text)| A collection of 100 full-text journals focused on aging research | Unknown [Contact Sales](https://about.ebsco.com/request-information?request=Request%20pricing&product=ageline-full-text) | [AgeLine EBSCO](https://about.ebsco.com/products/research-databases/ageline-full-text) |
| Medline (Full-Text)| A collection of 750 full-text journals focused on biomedical and health research. Includes a MeSH thesaurus to aid searching. | Unknown [Contact Sales](https://about.ebsco.com/request-information?request=Request%20pricing&product=medline-full-text) | [MedLine EBSCO](https://about.ebsco.com/products/research-databases/medline-full-text) |
| CINAHL (Full-Text)| A collection of 300 indexed full-text journals. | Unknown [Contact Sales](https://about.ebsco.com/request-information?request=Request%20pricing&product=cinahl-full-text)  Value: 155,240.63 | [CINAHL EBSCO](https://about.ebsco.com/products/research-databases/cinahl-full-text) |
| NACDA | Contains over 1500 studies on aging. LLM can use this as a source of reputable studies. Not only can study text be downloaded, but the actual data is aggregated and (seemingly) searchable - might be better to have a health researcher determine what data is most pertinent to the application. | Free through UA. | [NACDA](https://www.icpsr.umich.edu/sites/nacda/home) |
| IADRP | A full-text searchable collection of research on Dementia, Alzheimer's, and related topics. | Free | [IADRP](https://iadrp.nia.nih.gov/) | 
| National Health Care Surveys (CDC) | A collection of surveys on various health topics, including but not limited to senior care and assisted living. | Free | [NCHS](https://www.cdc.gov/nchs/healthcare-surveys/about/index.html) |
| Embase | Contains over 44 million records of biomedical data. | Unknown [Contact Sales](https://www.elsevier.com/products/embase/contact-us) | [Embase](https://www.elsevier.com/products/embase/resources) |


To most properly use these databases, a large scale site should likely:
Use large database search to find appropriate studies
Auto-load new studies into a vector database
Run use queries (or thread text) through this vector database.

However, should site developers want to maintain stricter control over what studies are vectorized, they can use the resources to find the most pertinent studies.

Additionally, the site as a whole should be searchable for LLMs in order to summarize anecdotal data from the site.

### Remaining Questions (for sponsor):

Are there any concerns for reporting clinical data through an LLM?

Should we put safeguards around any medication/exercise/food recommendations, focusing instead on habits/behaviors that can benefit seniors 
pschyologically and medically?
