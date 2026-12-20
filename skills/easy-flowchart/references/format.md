# Flowgorithm `.fprg` format reference (fileversion 3.0)

Reverse-engineered from FPRG Builder's prompt, normalizer, linter and renderer, then checked by
running `scripts/fprg_tool.py` on every example in `assets/`. It has not been checked against the
Flowgorithm desktop app itself. If a user depends on strict compatibility, open one delivered
file in Flowgorithm (File > Open) before relying on the rest.

## Document skeleton

```xml
<?xml version="1.0"?>
<flowgorithm fileversion="3.0">
    <attributes>
        <attribute name="name" value="Short title"/>
        <attribute name="authors" value="easy-flowchart"/>
        <attribute name="about" value="One sentence description"/>
        <attribute name="saved" value="2026-12-19 04:07:31 PM"/>   <!-- the tool fills this in -->
    </attributes>
    <function name="Main" type="None" variable="">
        <parameters/>
        <body> ...statements... </body>
    </function>
</flowgorithm>
```

Extra functions: `type` is the return type (`None`, `Integer`, `Real`, `String`, `Boolean`) and
`variable` names the returned variable, which must be declared in the body. Parameters:
`<parameters><parameter name="x" type="Integer" array="False"/></parameters>`. The renderer draws
Main first and the other functions to its right.

## Statements

| Tag | Attributes | Notes |
|---|---|---|
| `declare` | `name` `type` `array` `size` | `name="a, b, c"` is fine. Array: `array="True" size="10"`. Never `variables=` |
| `input` | `variable` | Needs an `output` prompt right before it. Array cell: `variable="arr[i]"` |
| `output` | `expression` `newline` | `newline="True"` is the default |
| `assign` | `variable` `expression` | The expression is required |
| `if` | `expression` | Children `<then>` and `<else>`, both required (`<else/>` when empty) |
| `while` | `expression` | Content directly inside. Runs while the condition is True |
| `for` | `variable` `start` `end` `direction` `step` | `direction` is `inc` or `dec`. Content directly inside. The counter must be declared |
| `do` | `expression` | Body first, then the condition. Repeats while True |
| `call` | `expression` | For example `Print(x, y)`. A function result is used inside an `assign` expression |
| `comment` | `text` | Not drawn |

## Expressions

- Comparison: `==  !=  <  >  <=  >=`. A single `=` inside a condition is a bug and the linter warns.
- Logic: `And  Or  Not`. Arithmetic: `+ - * / ^ Mod`. Text join: `&`.
- Literals: `"text"` with double quotes, `12`, `3.5`, `True`, `False`. Constant `pi`.
- Built-ins the linter knows: Abs Ceiling Floor Int Log Max Min Random Round Sign Sqrt Sin Cos Tan
  ArcSin ArcCos ArcTan Length Substring Find Char Ascii ToChar ToInteger ToReal ToString ToUpper
  ToLower RTrim LTrim Trim. Prefer Abs, Sqrt, Int, Random, Length, Log, Sin, Cos, Tan.
- Names are case-insensitive: letters, digits, underscore, no leading digit.

## XML escaping in attributes

| Write | As |
|---|---|
| `"` | `&quot;` |
| `&` | `&amp;` |
| `<` | `&lt;` |
| `>` | `&gt;` |

`expression="&quot;Total: &quot; &amp; total"` means `"Total: " & total`.
`expression="score &gt;= 60 And score &lt;= 100"` means `score >= 60 And score <= 100`.

The tool repairs raw quotes, `&`, `<` and `>` inside attribute values, but do not rely on it.
It rejects any file containing `<!DOCTYPE` or `<!ENTITY`.

## Patterns

All of these are in `tests/fixtures/patterns.fprg`, which the test suite lints.

**Menu loop**
```xml
<declare name="choice" type="Integer" array="False" size=""/>
<assign variable="choice" expression="0"/>
<while expression="choice != 3">
    <output expression="&quot;1 Add, 2 List, 3 Quit: &quot;" newline="True"/>
    <input variable="choice"/>
    <if expression="choice == 1">
        <then><output expression="&quot;Adding an item&quot;" newline="True"/></then>
        <else>
            <if expression="choice == 2">
                <then><output expression="&quot;Listing items&quot;" newline="True"/></then>
                <else/>
            </if>
        </else>
    </if>
</while>
```

**Validation loop, ask again until valid**
```xml
<output expression="&quot;Age (1 to 120): &quot;" newline="True"/>
<input variable="age"/>
<while expression="age &lt; 1 Or age &gt; 120">
    <output expression="&quot;Invalid. Age (1 to 120): &quot;" newline="True"/>
    <input variable="age"/>
</while>
```

**Accumulator:** declare `total`, `assign total = 0`, loop, `assign total = total + x`.

**Array loop**
```xml
<declare name="scores" type="Integer" array="True" size="5"/>
<declare name="i" type="Integer" array="False" size=""/>
<for variable="i" start="0" end="4" direction="inc" step="1">
    <output expression="&quot;Score &quot; &amp; (i + 1) &amp; &quot;: &quot;" newline="True"/>
    <input variable="scores[i]"/>
</for>
```

**Function with a return value:** declare the return variable in the function body, assign it, and
the end terminal reads `Return <variable>`. See `assets/example_checkout_discount.fprg`.

**Do loop:** `assets/example_scores_array.fprg` reads a score inside a `do` that repeats while the
score is out of range.

## Linter messages and fixes

| Message | Fix |
|---|---|
| Variable "x" used before declaration | Add a `declare` earlier in the same function. Each function has its own scope |
| declared more than once | Remove the duplicate declare |
| `<input>` not preceded by `<output>` | Add the question as an output |
| Unbalanced quotes or parentheses | Check escaping and brackets |
| Condition uses a single "=" | Use `==` |
| Unknown tag inside body | Use an allowed tag, for example nested `if` instead of `switch` |
| Function "X" is neither built-in nor user-defined | Define the function or fix the name |
| X value assigned to Y variable | Fix the type or the literal |
| Return variable "x" of function F is never declared | Declare it in the function body |

## What the tool repairs by itself

- `fileversion` forced to 3.0, missing `attributes` and its `name`, `authors`, `about`, `saved` added
- `declare variables=` renamed to `name`, type capitalised, `array` and `size` defaults filled
- `newline` added to `output`, `direction` and `step` added to `for`
- missing `then` or `else` added, `<body>` removed from inside loops
- raw `"` `&` `<` `>` inside attribute values escaped

It does not fix logic: undeclared variables, missing prompts and wrong operators are reported for
you to fix.
