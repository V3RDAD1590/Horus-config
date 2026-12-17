# Horus true config
Networking scripts allowing for DNS over Tor

There are several ways to have your own private domains inside Tor; here's mine.
The idea is simple: **one onion service** in front of an Apache, and Apache hands each visit to one of your local sites by the name the browser typed.
You type `blog.project`, Tor carries it to your onion, Apache reads `Host: blog.project` and passes it to the site on `127.0.0.2`.
The example uses the suffix `.project`; swap in your own if you'd like.

```
Firefox ──SOCKS5 (remote DNS)──> tor :9050 ──MapAddress *.project──> your .onion
        ──> tor (onion service) ──> Apache 127.0.0.1:8080 ──names.map──> 127.0.0.2  blog.project
                                                                     └─> 127.0.0.3  notes.project
```

I wrote this from memory as an example so **don't copy it**. 
```
<VirtualHost 127.0.0.1:8080>
    ServerName 3g2upl4pq6kufc4m.onion
    ProxyRequests Off
    ProxyPreserveHost On

    RewriteEngine On
    RewriteMap unitrium "txt:C:/PRIVATE NETWORK--Closed shell system/Marianas_web/network.map"

    # Look up the ENTIRE hostname in network.map. Works for any number of
    # dots in the name ( shas8sjelokicolaEs5.clos , ns1.shas8sjelokicolaEs5.clos, etc.)
    RewriteCond %{HTTP_HOST} ^([^:]+)
    RewriteCond ${names:${lower:%1}|NONE} ^(127\.[0-9.]+(:[0-9]+)?)$
    RewriteRule ^/?(.*)$ http://%1/$1 [P,L]
    RewriteRule ^ - [R=404,L]
    
    # Default fallback -> shas8sjelokicolaEs5.clos
    ProxyPass / http://127.0.0.132:80/
    ProxyPassReverse / http://127.0.0.132:80/
    
    ErrorLog  "logs/horus-gateway-error.log"
    CustomLog "logs/horus-gateway-access.log" combined
</VirtualHost>
```

In Tor Browser\Browser\TorBrowser\Data\Tor\torrc
```
DNSPort 53
AutomapHostsOnResolve 1
AutomapHostsSuffixes .exit, .onion, .clos, .loky, .project, .zion
HiddenServiceDir C:\PRIVATE NETWORK--Closed shell system\Marianas_web\shas8sjelokicolaEs5.clos
HiddenServicePort 8080 127.0.0.1:8080
MapAddress shas8sjelokicolaEs5.clos 3g2upl4pq6kufc4m.onion
```
## Tutorial

- **Tor**: on Windows the *Tor Expert Bundle* (`tor.exe`), on Linux the `tor` pkg.
- **Apache 2.4** with `mod_rewrite`, `mod_proxy` and `mod_proxy_http`.
- **Firefox** (or Tor Browser).
- Python if you want client keys (see *Invite-only*).

The example folder is `C:/horus/`. Copy this repository's files like this:

```
C:/horus/tor/torrc                 <- tor/torrc.example
C:/horus/apache/horus-gateway.conf <- apache/horus-gateway.conf
C:/horus/apache/names.map          <- apache/names.map
C:/horus/sites/blog/index.html     (your sites)
C:/horus/sites/notes/index.html
```

At the end of your `httpd.conf`:

```
LoadModule rewrite_module modules/mod_rewrite.so
LoadModule proxy_module modules/mod_proxy.so
LoadModule proxy_http_module modules/mod_proxy_http.so
Include "C:/horus/apache/horus-gateway.conf"
```

`names.map` is the map, one line per name:

```
blog.project        127.0.0.2:80
www.blog.project    127.0.0.2:80
notes.project       127.0.0.3:80
```

The gateway listens **only** on `127.0.0.1:8080`.

Each site has its own loopback address (all of 127.0.0.0/8 answers on Windows too).

Check the syntax and restart Apache:

```
httpd.exe -t
```

Then test the routing **without Tor**, pretending to be the browser:

```
#curl -H "Host: blog.project" http://127.0.0.1:8080/
#curl -H "Host: nobody.project" http://127.0.0.1:8080/    (-> 404)
```

## Hidden Service

`C:/horus/tor/torrc` (that's `tor/torrc.example`) has these two lines:

```
HiddenServiceDir C:/horus/tor/hs/project
HiddenServicePort 80 127.0.0.1:8080
```

Start Tor once:

```
tor.exe -f C:\horus\tor\torrc
```

Tor creates `C:/horus/tor/hs/project/` with the onion's keys and a `hostname` file holding its name (56 signs + `.onion`). **That folder is never shared or pushed to a repository**: whoever holds `hs_ed25519_secret_key` *is* your onion.

## TLDs

Put the name from `hostname` into this torrc line and restart Tor:

```
MapAddress *.project your56signs.onion
```

With the `*`, every `.project` name goes to the same onion; Apache tells them apart by `Host`. Make sure the ports are LISTENING; you can check with:

```
#netstat -ano | findstr "9050 8080"
  TCP    127.0.0.1:8080         0.0.0.0:0              LISTENING       4315
  TCP    127.0.0.1:9050         0.0.0.0:0              LISTENING       8520
```

(On Linux: `netstat -lntup` or `ss -lntp`. With Tor Browser's tor, the port is **9150**, not 9050.) And the whole path, no browser:

```
#curl --socks5-hostname 127.0.0.1:9050 http://blog.project/
```

`--socks5-hostname` matters: it hands Tor the **name**, not an IP. The first time takes a few seconds (Tor has to publish and find the onion).

## in Firefox

1. Open *Settings* → *Network Settings* → *Settings...*
2. Select *Manual proxy configuration*.
3. *SOCKS Host* `127.0.0.1`, *Port* `9050`, *SOCKS v5*.
4. Tick *Proxy DNS when using SOCKS v5* (without it Firefox asks your normal DNS for the name and finds nothing).
5. Click OK.
6. In `about:config` create `browser.fixup.domainsuffixwhitelist.project` = `true`, so `blog.project` in the address bar opens the site instead of searching for it.

Type `http://blog.project/` and that's it!

With this Firefox **everything** goes through Tor. To actually hide, use Tor Browser (put the `MapAddress` in its torrc: `Browser/TorBrowser/Data/Tor/torrc`, port 9150).

## Invite-only

The `.project` names are **not secret**: anyone with your onion can send `Host: blog.project`. Tor's real lock is *client authorization*: without its key, nobody can even find the onion.

```
#python tools/gen_client_auth.py your56signs friend
```

- `friend.auth` → on the server, inside `C:/horus/tor/hs/project/authorized_clients/`
- `friend.auth_private` → to the friend, in the folder his `ClientOnionAuthDir` names (over a separate channel; it's his key).

Restart both Tor processes.

(This replaces the old v2 `HiddenServiceAuthorizeClient stealth …`, which Tor now skips as obsolete.)

## DNS over Tor

For programs that can't do SOCKS with remote DNS:

```
DNSPort 127.0.0.1:9053
AutomapHostsOnResolve 1
AutomapHostsSuffixes .exit,.onion,.project
```

Finally, check that it answers:

```
#nslookup -port=9053 blog.project 127.0.0.1        (Windows)
#dig @127.0.0.1 -p 9053 blog.project                (Linux)
```

The answer is a stand-in address from `127.192.0.0/10` (for example `127.201.50.50`), not a real one: Tor remembers which name it stands for. Tested: **every** `.project` name gets the same one, because they all go to the same onion; for the web that doesn't matter, the browser still sends the name in `Host`. That address only works if the connection comes back through Tor: on Linux with `TransPort` and a firewall rule:

```
TransPort 127.0.0.1:9040
#iptables -t nat -A OUTPUT -p tcp -d 127.192.0.0/10 -j REDIRECT --to-ports 9040
```

plus your resolver sending only `.project` to Tor (dnsmasq: `server=/project/127.0.0.1#9053`).
**Windows has no `TransPort`**: there, use the SOCKS path. Port 53 from the old torrc needs root on Linux and can clash with another service; 9053 doesn't.

## Troubleshooting

```
curl to 8080 gives 404             the name isn't in names.map (or has capitals in the map)
curl to 8080 gives 502/503         the 127.0.0.x site isn't listening
--socks5-hostname hangs and fails  Tor hasn't published the onion yet; wait, or MapAddress miscopied
Firefox searches instead of opening  the about:config line of "in Firefox" missing, or type http:// in front
Firefox finds nothing              "Proxy DNS when using SOCKS v5" not ticked
```

## Note
 **Never share the `hs/` folder or an `.auth_private`.**
 
[![DOI](https://zenodo.org/badge/github/1500008943.svg)](https://doi.org/10.5281/zenodo.25312516)

*"Knowledge is free"*
