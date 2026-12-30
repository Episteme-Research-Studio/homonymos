# Security

`homonymos serve` runs a small HTTP service for OpenRefine. By default it listens on
127.0.0.1 only, answers read-only requests, refuses request bodies over 5 MB and JSONP
callbacks that are not plain names, and escapes all record text in its preview pages.
Bind it to another address (`--host`) only on a network you trust: it has no
authentication.

Please report a vulnerability privately to denis@epistemeresearchstudio.com rather than
in a public issue. You will get an answer within a week.
