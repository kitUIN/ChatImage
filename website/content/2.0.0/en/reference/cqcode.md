## Image tag structure {#image}

```text
[CQ:image,file=cabin.png,url=https://chatimage.kituin.fun/media/cabin.png]
```

A CQ image tag uses single square brackets and must start with `[CQ:image,`. ChatImage reads the first `url` parameter; `file` is optional. A tag containing only a file name or platform ID has nothing for the client to fetch and stays plain text. The display label comes from each viewer's client language.

## Escaping special characters {#escape}

Inside CQ parameters, encode `,`, `[`, `]`, and `&` as `&#44;`, `&#91;`, `&#93;`, and `&amp;`. For example, `?w=40&amp;h=30` decodes cleanly to `?w=40&h=30`. Note that CICode uses [different escaping rules](doc:reference.cicode#escape).

## Turning CQCode recognition off {#toggle}

Setting `cqCode` to `false` leaves CQ tags untouched in chat, and neither broken tags nor the URLs inside them trigger separate previews. You can [compare both modes interactively](doc:guide.cqcode).
