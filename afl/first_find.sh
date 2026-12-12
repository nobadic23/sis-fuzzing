#!/bin/bash
awk '
/^===/ {if(d)print d,r,n; d=$2; r=n="-"}
/crashes\/id:/ {split($0,a,"time:"); t=a[2]+0}
/SUMMARY:.*SEGV/ {if(r=="-"||t<r)r=t}
/SUMMARY:.*overflow/ {if(n=="-"||t<n)n=t}
END {if(d)print d,r,n}
' results/crash_summaries.txt
