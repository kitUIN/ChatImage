A CICode wraps `CICode` and comma-separated `key=value` pairs inside double square brackets. Both the keyword and parameter names are case-sensitive, and only `url` is required.

```text
[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Cabin,pre=(,suf=),nsfw=false]]
```

That example renders as `(Cabin)`. If you'd rather not build tags by hand, try the interactive generator in [Send CICode](doc:guide.cicode).

## url {#url}

The image address (string)—**required, and must appear only once**. Use a full `https://` or `http://` URL for web images. Inside a CICode, the URL doesn't need a file extension as long as the client can download and decode a valid image.

For local files, [drop the image into chat](doc:guide.paste#drop) instead: ChatImage puts a temporary `ci-draft://` placeholder in `url` and swaps it for a `ci://` reference after a V2 upload finishes. Never paste local file paths into chat—incoming `file:///` links won't read files from a viewer's computer, and the web simulator only uses files you explicitly select.

## name {#name}

The display label (string). If omitted, each viewer's client supplies a localized default such as `Image`. Enter just the name itself; the brackets come from `pre` and `suf`. When [Use file names](doc:guide.paste#name) is on, you can still edit this value before sending.

## pre {#pre}

Text shown before the name (string, defaults to `[`; alias `prefix`). For example, use `pre=(` for parentheses or `pre=` for no prefix at all.

## suf {#suf}

Text shown after the name (string, defaults to `]`; alias `suffix`). Use `suf=)` for a closing parenthesis or `suf=` to omit the suffix.

## nsfw {#nsfw}

Confirmation flag (boolean: `true` or `false`, defaults to `false`). Setting `nsfw=true` prompts viewers who have warnings enabled to confirm before loading the preview. Note that it only guards display—it does not control who can fetch the image. See [View confirmation](doc:guide.confirmation).

## Escaping special characters and invalid codes {#escape}

If a label or URL contains characters that conflict with CICode syntax, escape them as follows:

| Character you want | Write in the field |
| --- | --- |
| Comma `,` | `&#44;` |
| Trailing `]` or consecutive `]` | `&#93;` for each `]` |
| Literal `&#` | `&#38;#` |

For instance, `name=A&#44;B` displays as `[A,B]`. Only the **first `=`** in each field splits key and value, so additional `=` signs, `&` query separators, and existing percent-encoding in URLs can stay untouched. Missing `url`, duplicate `url`, or invalid booleans like `nsfw=1` make the whole tag invalid, leaving it as plain text without extracting its inner link.
