#!/usr/bin/env python3
import binascii
import hashlib
import json
import sys
import asyncio
import aiohttp
import requests

# This function calculates the checksum
def md5_checksum(data):
    return hashlib.md5(data.encode()).hexdigest()

# Complete this function to get your unique port from the server
def find_port(md5):
    url = "http://100.26.120.158:5000/port"
    payload = {"ID": md5}

    try:
        response = requests.post(url, json=payload, timeout=5)
        data = response.json()
    except Exception:
        return -1
    
    # Checks if port even exists
    if "Port" not in data:
        return -1
    
    # Convert port string to an int
    try:
        port = int(data["Port"])
    except Exception:
        return -1

    # Handles invalid checksum or bad port
    if data.get("ID") == "INVALID ID" or port < 0:
        return -1
    
    return port

async def send_compute_request(session, md5, port, n1, n2, verbose):
    url = f"http://100.26.120.158:{port}/compute"
    payload = {"ID": md5, "N1": n1, "N2": n2}

    # Waits for response text, if none then error
    try:
        async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=5)) as resp:
            text = await resp.text()
    except Exception:
        if verbose:
            print(json.dumps({"Answer": "Error"}))
        return "Error"

    # If verbose is on, dump the server text
    if verbose:
       print(text)

    # Convert from json format to python
    try:
        data = json.loads(text)
        ans = data.get("Answer", "Error")
        return str(ans)
    except Exception:
        return "Error"

# Classifies the type of server response (float, int, or error)
def classify_mode(answers_list):
    if answers_list:
        total_responses = len(answers_list)
    else:
        total_responses = 0

    if total_responses == 0:  
        return "error"

    error_count = 0 
    integer_count = 0  
    float_count = 0 

    for answer in answers_list:
        answer_str = str(answer).strip()
        if answer_str.lower() == "error":
            error_count += 1
            continue

        # Make sure the answer is actually a number
        try:
            numeric_value = float(answer_str)
        except Exception:
            error_count += 1
            continue

        # Check if it's an int or float
        if "." in answer_str:
            if numeric_value.is_integer():
                integer_count += 1
            else:
                float_count += 1
        else:
            integer_count += 1

    # Calculate to decide the category
    error_ratio = error_count / total_responses
    integer_ratio = integer_count / total_responses
    float_ratio = float_count / total_responses

    # If there are too many errors (timeouts or rejects)
    if error_ratio > 0.05: 
        return "error"

    # If most of the results are ints
    if integer_ratio >= float_ratio and integer_ratio >= 0.5:
        return "int"

    # If most of the results are floats (leftover)
    return "float"


# Runs a burst of requests concurrently and measures RPS
async def run_burst(md5, port, n1, n2, burst_size, verbose):
    import time
    start_time = time.time()    # Start timer

    async with aiohttp.ClientSession() as session:
        tasks = []  # Holds all async requests
        for _ in range(burst_size):
            tasks.append(asyncio.create_task(send_compute_request(session, md5, port, n1, n2, verbose)))
        answers = await asyncio.gather(*tasks) 

    elapsed = time.time() - start_time  # Calc how long the burst took
    achieved_rps = burst_size / elapsed if elapsed > 0 else float("inf")

    # Rounded for neatness and readibility
    if verbose:
        print(json.dumps({"burst_size": burst_size, "rps": round(achieved_rps, 3)}))

    return answers, achieved_rps


# Complete this function to find the first and second rate limits for your own account
def find_limits(md5, port, first_number=0.0, second_number=0.0, verbose=False):
    if port == -1:
        return 0, 0
    
    # burst_sizes = [1, 2, 4, 6, 8, 10]
    # burst_sizes = [1, 2, 5, 10, 20, 40, 60, 80, 81, 82, 83, 84, 85, 90] # First threshold testing
    # burst_sizes = [1, 2, 5, 10, 40, 80, 120, 160, 200, 240, 280, 330] # Second threshold testing #1
    # burst_sizes = [1, 2, 5, 10, 40, 80, 120, 160, 200, 240, 280, 330, 360, 390, 400, 410] # Second threshold testing #2
    burst_sizes = [1, 2, 5, 10, 40, 80, 120, 160, 200, 240, 280, 330, 400, 450, 500, 600]

    results = []

    async def do_all_bursts():
        out = []
        for size in burst_sizes:
            answers, rps = await run_burst(md5, port, first_number, second_number, size, verbose)
            mode = classify_mode(answers)
            out.append({"burst_size": size, "achieved_rps": rps,"mode": mode})
            await asyncio.sleep(2) # Pauses for 2 secs between bursts to prevent overwhelming the server

             # Stops when rate limit exceeded
            if mode == "error":                                      
                if verbose:                                          
                    print(json.dumps({"Stopping early": "server rejecting further bursts"}))
                break
        return out

    try:
        results = asyncio.run(do_all_bursts())
    except RuntimeError:
        # Just in case we’re alr inside an event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        results = loop.run_until_complete(do_all_bursts())
        loop.close()

    first_limit = 0
    second_limit = 0

    for row in results:
        mode = row["mode"]
        rate = row["achieved_rps"]

        # First threshold
        if first_limit == 0 and mode == "int":
            first_limit = rate

        # Second threshold
        if second_limit == 0 and mode == "error":
            second_limit = rate

        # Stop if both thresholds are found
        if first_limit != 0 and second_limit != 0:  
            break 

    # Rounded to nearest integer 
    if isinstance(first_limit, float):
        first_limit = int(round(first_limit)) 
    if isinstance(second_limit, float):
        second_limit = int(round(second_limit))  

    return first_limit, second_limit


def main():
    verbose = False 
    if len(sys.argv) < 4:
        print(f"Usage: {sys.argv[0]} <Last 4 digits of Cougar ID> <first_number> <second_number> <-v (Verbose Option)>")
        sys.exit(1)

    md5 = md5_checksum(sys.argv[1])  
    first_number = float(sys.argv[2]) 
    second_number = float(sys.argv[3])  

    port = find_port(md5)

    print(f"MD5: {md5}", f"Port: {port}", sep=",") 

    # Sets verbose to true if a 4th arg exists
    if len(sys.argv) > 4: 
        verbose = True 

    first_limit, second_limit = find_limits(md5, port, first_number, second_number, verbose) 

    print(f"MD5: {md5}", f"Port: {port}", f"First Limit: {first_limit}", f"Second Limit: {second_limit}", sep=",")
    print(verbose)

if __name__ == "__main__":
    main()
