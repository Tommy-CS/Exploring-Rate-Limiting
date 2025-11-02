# Exploring Rate Limiting
This project explores rate limiting behavior in web servers using Python by sending bursts of concurrent HTTP requests and measuring how performance changes at different speeds. It was developed for my Computer Networks class using Docker to containerize the environment for testing.

## Overview
The goal of this project was to identify two **rate limit thresholds** of a remote compute server:
- **First Threshold:** When responses change from floating-point values to rounded integers  
- **Second Threshold:** When the server starts rejecting requests entirely with an `Error` message  

The Python script (`Template.py`) uses **asyncio** and **aiohttp** to send multiple POST requests per burst, track **requests per second (RPS)**, and classify responses as float, int, or error. It pauses briefly between bursts to avoid overloading the server, detects when the limit is reached, and prints both thresholds automatically.

## How It Works
1. The client first contacts the server’s `/port` endpoint using a **MD5 hash** of the last four digits of the Cougar ID to receive a unique port number.  
2. It then sends repeated POST requests to the `/compute` endpoint with two numbers (`N1` and `N2`).  
3. As the rate increases, the server behavior changes:
   - **Normal:** returns a precise decimal (e.g., 7.85375)
   - **Mild Limit:** returns rounded integers (e.g., 7)
   - **Severe Limit:** returns an `Error` response  

The script records the achieved RPS, classifies responses, and identifies where these transitions occur.

## Tools & Libraries
- **Python 3.11**
- **aiohttp** – async HTTP client for high-speed requests  
- **asyncio** – handles concurrency and scheduling bursts  
- **requests** – retrieves the unique port assignment  
- **hashlib** – computes MD5 hashes for authentication  
- **Docker** – used to containerize and test the script in a consistent environment

## Example Output
```bash
$ python3 Template.py <last4_of_ID> 3.14 2.15
MD5: caa202034f268232c26fac9435f54e15,Port: 4083,First Limit: 179,Second Limit: 268
False
```

## Screenshots

### Without Verbose Mode (-v flag not used)
<img src="https://github.com/user-attachments/assets/f7d29d60-a0b4-4a2e-823c-964575bf06db" width="600"/> 

### With Verbose Mode (-v flag used)
- This run uses the -v flag, which enables detailed output. It displays every individual server response, the calculated requests per second (RPS) for each burst, and the exact point where the server begins rejecting requests.

<img src="https://github.com/user-attachments/assets/110f8691-8876-46ab-9855-7a0c247eaca5" width="600"/> 
.
.
.
<img src="https://github.com/user-attachments/assets/d5ee47f6-71a3-4bd0-9496-27f0d6afc6a2" width="600"/> 



## Results
Testing showed that the server began rejecting requests much faster when overloaded repeatedly or too quickly. This behavior reflects "adaptive rate limiting," where a server dynamically lowers limits in response to recent activity. As a result, several rounds of testing were performed to confirm the points where the responses shifted from floating-point to integer values (first threshold) and from integers to errors (second threshold).

## Results Table

| **Testing** | **First Threshold (RPS)** | **Second Threshold (RPS)**  |
|:-------|:----------------------:|:----------------------:|
| 1 | 169 | 256 |
| 2 | 155 | 250 |
| 3 | 153 | 271 |
| 4 | 200 | 267 |
| 5 | 165 | 249 |
| Average | 168.4 | 258.6 |

The results show that the first threshold occurs around 150 to 200 RPS, while the second threshold appears around 250 to 270 RPS.

## Conclusion - What is Rate Limiting? Why is it important?
Rate limiting is a mechanism that controls how many requests a user or client can send to a server within a certain time period. It’s used to prevent systems from being overloaded by too many requests at once. This helps keep the server stable, ensures fair access to resources for all users, and protects against things such as denial-of-service attacks. In this experiment, rate limiting was shown through the server’s changing responses as the request rate increased, showing how it gradually reduced accuracy and eventually stopped accepting requests when the limit was exceeded.

