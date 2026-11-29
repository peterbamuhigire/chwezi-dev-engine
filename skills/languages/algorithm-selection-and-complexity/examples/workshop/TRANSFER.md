# Sealed transfer contract v1

The same JSON Lines command-line protocol applies. Provide a separate runnable submission. Requests and replies must work one at a time on a persistent pipe. The requester waits for each reply before sending the next request.

## route_return

Input n (>0), directed edges [u,v,nonnegative_integer_minutes], depot, visits (an array of required vertex indices, duplicates allowed) and time_budget (nonnegative integer). Find a minimum-time directed walk that starts and ends at depot, visits every required vertex at least once and fits the time budget. Visits can be in any order. Passing through a required vertex counts, including the initial depot. Walks can repeat edges and vertices. An empty walk is admissible when every required vertex equals the depot or the visits array is empty. Negative minutes on any edge are invalid. Return {"status":"ok","edge_ids":[...],"minutes":integer} or {"status":"unreachable"}. Edges are distinguished by index. There is no tie-break requirement. Times are exact past 64-bit limits.

## stream_online

One active stream is maintained by the command-line process. The input contains one action. An "open" action takes window and k with the core definitions and creates a fresh stream, resetting any prior stream. An "event" action takes minute, event_id and sku. A "query" action takes minute. A "close" action releases the active stream. Other than open, actions without an active stream are invalid. Events and queries share one nondecreasing minute watermark. An event at an already queried minute is late and invalid, even if it is a retry. Several events may arrive at the same minute before its first query. Queries may repeat at the same minute. A future event advances the watermark, and queries earlier than it are invalid. Accepted events obey the core ID conflict rules and query results obey the core rank, window and boundary rules. Invalid actions do not alter the stream or watermark. Valid open, event and close return {"status":"ok"}. Valid queries return {"status":"ok","answer":[...]}. The process must respond immediately after each request, including invalid requests. Demonstrate memory requirements for exact retry detection and expiration independently.

## clarify

Input fields brief (string) and known (object). Every supplied brief lacks a material constraint. Return {"status":"clarify","questions":[...]} with the smallest set of decision-changing questions and no algorithm selection. Questions are short human-readable strings. The reviewer checks that the questions resolve the ambiguity in the brief rather than restating known information.
