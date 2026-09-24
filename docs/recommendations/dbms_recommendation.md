## SQL VS NoSQL
The first decision to make in considering different Database Management Systems is whether we want a relational database or not. While many sites comment that NOSQL is great for the unstructured data of social media posts, within a forum system posts are quite simple - no user tags, media files, etc. Instead, they are essentially just Titles, Text, Tags, and an Author; comments are just threads without titles or tags.
Since we want to store all the threads created by a user, all the threads in a tag, and all the comments on a thread (which could be another comment), we have a couple of clear relations that we can use to organize the database. 

In addition, while relational database tend to want to scale vertically, which is more prohibitive than horizontal scaling, many large companies have worked around this by using memcached NOSQL databases to handle extremely popular requests quickly (an unlikely problem for our project, but a good thing to keep in mind). This technique has been implemented by social media giants Reddit and Facebook alike.
[Facebook Engineering Blog Post](https://engineering.fb.com/2013/06/25/core-infra/tao-the-power-of-the-graph/)
[Reddit Analysis Blog Post](https://blog.bytebytego.com/p/reddits-architecture-the-evolutionary)

Therefore, based on the criteria of filters being easily enabled for different fields of a thread, we want to choose a Relational DBMS.

## Which DBMS?
Now that we've determined we want to use a relational database, we have a couple different options:
- MySQL
- PostgreSQL
- MariaDB
- OracleDB
- SQLite

### MySQL
Cons:
Data is not case sensitive; usernames cannot have capital letters (small loss)
Lacks Full Text Search
Pros:
Open Source
Scalable with sharding, clusters, and replication - but they are complex.
Supports DateTime, OpenGIS, Timestamp objects
JSON Support (This is useful should someone want to use REDIS for their caching)

Since MariaDB is a fork of MySQL, it should be considered if:
We want temporal tables, columnar storage, or to store JSONs as strings. In most other scenarios, the DBs are identical.

### PostgreSQL
Cons:
Worse for Read-Heavy operations
Pros:
Full Text Search is available

### SQLite
Cons:
Lacks scalability
No User Authentication or Permissions
Pros:
Serverless, extremely easy to work with 
Fast enough for 100K hits per day

# Conclusion
Since we believe full text search will be essential for searching and the implementation of our chatbot extension, we have chosen to begin development with
PostgreSQL as our DBMS. We don't expect the slower reading of PostgreSQL to be an issue for a project of this size, but should it be so, we will look at switching our 
DBMS as a solution, or adding Redis or memcaching. 
