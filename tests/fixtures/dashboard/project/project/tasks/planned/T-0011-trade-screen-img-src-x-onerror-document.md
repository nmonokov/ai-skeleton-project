---
id: T-0011
title: Trade screen <img src=x onerror="document.title='XSS'">
domain: interface
---

## Goal

Everything here must stay text: <script>document.title = "XSS"</script> <b onclick="alert(1)">bold</b>

- [javascript link](javascript:document.title='XSS')
- [data link](data:text/html,<script>alert(1)</script>)
- [web link](https://example.com/a?b=1&c=2)
- ![remote picture](https://example.com/pixel.png)
- [outside](../../../../secret.md)
- [relative](../../knowledge/world/tides.md)
