#!/usr/bin/env python3
import re, sys, json, csv
from dataclasses import dataclass
from collections import Counter

# ANSI color codes
COLORS = {
    "KEYWORD": "\033[96m",
    "IDENTIFIER": "\033[94m",
    "NUMBER": "\033[93m",
    "STRING": "\033[92m",
    "CHAR": "\033[92m",
    "OPERATOR": "\033[95m",
    "DELIMITER": "\033[91m",
    "PREPROCESSOR": "\033[90m",
    "RESET": "\033[0m"
}

@dataclass
class Token:
    type: str
    value: str
    line: int
    column: int

    def __repr__(self):
        color = COLORS.get(self.type, "")
        reset = COLORS["RESET"]
        return f"{color}{self.type:<15} {self.value:<25} line={self.line:<3} col={self.column:<3}{reset}"

class LexerError(Exception):
    pass

class Lexer:
    def __init__(self):
        self.keywords = {
            "int","float","char","if","else","for","while","return","void",
            "printf","main","double","long","short","switch","case","break","continue","default","do","sizeof","struct"
        }

        token_spec = [
            ("PREPROCESSOR", r'\#[^\n]+'),
            ("ML_COMMENT",   r'/\*[\s\S]*?\*/'),
            ("SL_COMMENT",   r'//[^\n]*'),
            ("STRING",       r'"(\\.|[^"\\])*"'),
            ("CHAR",         r"'(\\.|[^'\\])'"),
            ("HEX",          r'0[xX][0-9a-fA-F]+'),
            ("BIN",          r'0[bB][01]+'),
            ("FLOAT",        r'\d+\.\d+([eE][+-]?\d+)?'),
            ("INT",          r'\d+'),
            ("ID",           r'[A-Za-z_]\w*'),
            ("OP",           r'==|!=|<=|>=|\+\+|--|\+=|-=|\*=|/=|&&|\|\||->|<<|>>|%='
                             r'|[+\-*/%=&|^~<>!?:]'),
            ("PUNC",         r'[;,()\[\]{}.]'),
            ("NEWLINE",      r'\n'),
            ("SPACE",        r'[ \t\r]+'),
            ("MISMATCH",     r'.'),
        ]
        self.master = re.compile("|".join(f"(?P<{n}>{p})" for n,p in token_spec), re.MULTILINE)

    def tokenize(self, code):
        line_num = 1
        line_start = 0
        lines = code.splitlines()

        for mo in self.master.finditer(code):
            kind = mo.lastgroup
            val = mo.group()
            start = mo.start()
            col = start - line_start + 1

            if kind == "NEWLINE":
                line_num += 1
                line_start = mo.end()
                continue
            if kind in ("SPACE","SL_COMMENT","ML_COMMENT"):
                if kind=="ML_COMMENT":
                    line_num += val.count("\n")
                    if "\n" in val:
                        last_nl = val.rfind("\n")
                        line_start = mo.start()+last_nl+1
                continue

            if kind=="ID":
                token_type = "KEYWORD" if val in self.keywords else "IDENTIFIER"
            elif kind=="INT": token_type="NUMBER"
            elif kind=="HEX": token_type="NUMBER"
            elif kind=="BIN": token_type="NUMBER"
            elif kind=="FLOAT": token_type="NUMBER"
            elif kind=="STRING": token_type="STRING"
            elif kind=="CHAR": token_type="CHAR"
            elif kind=="OP": token_type="OPERATOR"
            elif kind=="PUNC": token_type="DELIMITER"
            elif kind=="PREPROCESSOR": token_type="PREPROCESSOR"
            elif kind=="MISMATCH":
                bad_line = lines[line_num-1] if 0<=line_num-1<len(lines) else ""
                raise LexerError(f"Unexpected character {val!r}", line_num, col)
            yield Token(token_type,val,line_num,col)

def analyze_code(source):
    lexer = Lexer()
    tokens = list(lexer.tokenize(source))

    # Print colorized tokens
    print("\n📘 TOKENS RECOGNIZED:")
    for t in tokens:
        print(t)

    # Summary
    counts = Counter(t.type for t in tokens)
    print("\n📊 SUMMARY REPORT:")
    for ttype,cnt in counts.items():
        print(f"  {ttype:<15} -> {cnt}")

    # Export JSON and CSV
    with open("tokens.json","w",encoding="utf-8") as jf:
        json.dump([t.__dict__ for t in tokens], jf, indent=4)
    with open("tokens.csv","w",newline="",encoding="utf-8") as cf:
        writer = csv.writer(cf)
        writer.writerow(["Type","Value","Line","Column"])
        for t in tokens:
            writer.writerow([t.type,t.value,t.line,t.column])
    print("\n✅ Tokens exported to 'tokens.json' and 'tokens.csv'")

    return tokens

if __name__=="__main__":
    if len(sys.argv)>1:
        filename = sys.argv[1]
        with open(filename,"r",encoding="utf-8") as f:
            code = f.read()
    else:
        print("💬 Enter your C code (Ctrl+D/Ctrl+Z to end):")
        code = sys.stdin.read()
    try:
        analyze_code(code)
    except LexerError as e:
        print(e)
