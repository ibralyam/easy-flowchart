Here is the score check flowchart.

```fprg
<?xml version="1.0"?>
<flowgorithm fileversion="2.0">
    <function name="Main" type="None" variable="">
        <body>
            <declare variables="score" type="integer"/>
            <output expression=""Enter score: ""/>
            <input variable="score"/>
            <while expression="score < 0">
                <body>
                    <output expression=""Score cannot be negative""/>
                    <input variable="score"/>
                </body>
            </while>
            <if expression="score >= 60">
                <then>
                    <output expression=""Passed: " & score"/>
                </then>
            </if>
            <output expression=""Done, average = " & total"/>
        </body>
    </function>
</flowgorithm>
```
