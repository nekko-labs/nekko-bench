# Optimization measurements

[Methods, scope and contributor guide](impact.md)

|Policy|N|Exact|Layout|Values|Capped|Input|Output|ms|Prefill ms|p95 ms|Decode tok/s|Tokens/exact|ms/exact|Line-trimmed|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|raw|24|8|20|24|0|246.92|32.75|261.47|41.29|526.63|156.55|839.0|784.42|18|
|full|24|14|22|24|0|4264.92|27.67|708.04|485.22|1059.12|134.11|7358.71|1213.78|22|
|optimized|24|14|22|24|0|2563.92|27.67|503.23|292.31|828.98|141.74|4442.71|862.67|22|
|focused|24|11|22|24|0|2382.83|27.67|464.85|262.64|791.14|145.9|5259.27|1014.21|22|

## Mean input tokens

~~~text
raw        #################################### 32.75
full       ############################## 27.67
optimized  ############################## 27.67
focused    ############################## 27.67
~~~

## Mean request ms

~~~text
raw        ### 41.29
full       #################################### 485.22
optimized  ###################### 292.31
focused    ################### 262.64
~~~

## Exact answers by task

|Task|raw|full|optimized|focused|
|---|---|---|---|---|
|incident|0|8|8|5|
|summary|0|0|0|0|
|copy|8|6|6|6|

## Offline routing replay

|Selection|Cases|Q4 cases|Correct|Tokens|ms|Calls|
|---|---|---|---|---|---|---|
|Q3|48|0|24|141.81|87.72|1|
|Q4|48|48|41|159.81|256.06|1|
|Q4 for dispatch|48|16|29|150.15|145.56|1|

## Bounded edits replay (16 attempts per policy)

|Policy|Pass|Calls|Third calls|Feedback retries|Denied|Finished with edit|Tokens/pass|ms/pass|
|---|---|---|---|---|---|---|---|---|
|full|8|32|0|0|0|16|17710.75|2178.2|
|optimized|8|34|2|0|2|14|11628.25|1659.63|
|references|8|34|2|0|2|14|11661.0|1657.83|
|retry|10|40|8|6|6|10|11049.4|1599.12|
