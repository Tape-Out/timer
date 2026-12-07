<div align="center">

<h1>timer</h1>

<a href="https://github.com/Tape-Out/xrspec"><img alt="spec" src="https://img.shields.io/badge/spec-v0.3-2E3440?style=flat-square"></a>
<img alt="lang" src="https://img.shields.io/badge/lang-BSV-4C6A92?style=flat-square">
<img alt="bus" src="https://img.shields.io/badge/bus-flat-5E81AC?style=flat-square">
<a href="LICENSE-MIT"><img alt="MIT" src="https://img.shields.io/badge/MIT-5E81AC?style=flat-square"></a>
<a href="LICENSE-APACHE"><img alt="Apache-2.0" src="https://img.shields.io/badge/Apache--2.0-6D8CB5?style=flat-square"></a>
<a href="LICENSE-MULAN"><img alt="MulanPSL-2.0" src="https://img.shields.io/badge/MulanPSL--2.0-8FC6D6?style=flat-square"></a>

<sub>Several channels with compare, capture, software IRQ injection and ID registers.</sub>

</div>

<hr>

<h3>Configuration</h3>

<div align="center">
<table>
<tr><th align="center" valign="middle"><small>Knob</small></th><th align="center" valign="middle"><small>Default</small></th><th align="center" valign="middle"><small>Type / Domain</small></th><th align="center" valign="middle"><small>Description</small></th></tr>
<tr><td align="center" valign="middle"><small><code>channels</code></small></td><td align="center" valign="middle"><small><code>2</code></small></td><td align="center" valign="middle"><small><code>[1, 8]</code></small></td><td align="center" valign="middle"><small>Parameter channels</small></td></tr>
<tr><td align="center" valign="middle"><small><code>capture</code></small></td><td align="center" valign="middle"><small><code>False</code></small></td><td align="center" valign="middle"><small><code>bool</code></small></td><td align="center" valign="middle"><small>Feature toggle capture</small></td></tr>
</table>
</div>

<details>
<summary><sub>Register Map</sub></summary>

<br />

<div align="center">
<table>
<tr><th align="center" valign="middle"><small>Offset</small></th><th align="center" valign="middle"><small>Register</small></th><th align="center" valign="middle"><small>Description</small></th></tr>
<tr><td align="center" valign="middle"><small><code>0x000</code></small></td><td align="center" valign="middle"><small><code>ctrl</code></small></td><td align="center" valign="middle"><small>global control</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x004</code></small></td><td align="center" valign="middle"><small><code>presc</code></small></td><td align="center" valign="middle"><small>prescaler</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x008</code></small></td><td align="center" valign="middle"><small><code>cnt</code></small></td><td align="center" valign="middle"><small>free running counter</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x010</code></small></td><td align="center" valign="middle"><small><code>cmp</code></small></td><td align="center" valign="middle"><small>compare value, one per channel</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x030</code></small></td><td align="center" valign="middle"><small><code>capt</code></small></td><td align="center" valign="middle"><small>counter latched on the channel input edge</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x050</code></small></td><td align="center" valign="middle"><small><code>ista</code></small></td><td align="center" valign="middle"><small>match status, write one to clear</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x054</code></small></td><td align="center" valign="middle"><small><code>ien</code></small></td><td align="center" valign="middle"><small>match interrupt enable</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x058</code></small></td><td align="center" valign="middle"><small><code>irq_set</code></small></td><td align="center" valign="middle"><small>software interrupt injection (write 1 to set)</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x05C</code></small></td><td align="center" valign="middle"><small><code>irq_clr</code></small></td><td align="center" valign="middle"><small>software interrupt clear (write 1 to clear)</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x0F4</code></small></td><td align="center" valign="middle"><small><code>arch_id</code></small></td><td align="center" valign="middle"><small>architecture identifier</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x0F8</code></small></td><td align="center" valign="middle"><small><code>cap</code></small></td><td align="center" valign="middle"><small>hardware capability mask</small></td></tr>
<tr><td align="center" valign="middle"><small><code>0x0FC</code></small></td><td align="center" valign="middle"><small><code>version</code></small></td><td align="center" valign="middle"><small>IP revision identifier</small></td></tr>
</table>
</div>

</details>

<hr>

<h3>Usage</h3>

```console
$ ran lint timer
$ ran test timer
$ ran export timer -f rdl
```

<hr>

<h3>License</h3>

Licensed under [MIT](LICENSE-MIT), [Apache-2.0](LICENSE-APACHE), or [MulanPSL-2.0](LICENSE-MULAN).
