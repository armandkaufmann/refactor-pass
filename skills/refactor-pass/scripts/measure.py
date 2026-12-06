#!/usr/bin/env python3
# Copyright (c) 2026 Armand Kaufmann. MIT License: https://github.com/armandkaufmann/refactor-pass
"""How long a codebase's files and functions are, against the codebase itself.

For each language in the scope, the 70th, 80th and 90th percentiles of file
length and function length, weighted by lines as Alves et al. do it: the
90th is the length that 90% of the code is in files (or functions) no longer
than. Alves et al. use the three as bands of rising risk, and so does this:
a file or function is in the 70th, 80th or 90th band when it's at least as
long as that percentile and past the floor, over 220 code lines for a file
and 45 for a function (the catalogue's reference points, in its Measuring
section), so that a codebase of small files flags none of them. The 80th
and 90th bands are big; the 70th is worth a closer look. The file or
function a percentile falls in is in its band, since part of its lines are
past it; in a small codebase that's often the biggest few.

When one file holds a tenth of a language's file lines and is half as long
again as any other, the percentiles lean on it: it's its own 90th, and
every cut falls in it, so nothing shorter reaches a band. Then that
language's files are put in bands by the reference points instead: >220 for
over 220 code lines, worth a closer look, and >440 for over 440, big. The
same goes for functions, with >45 and >75. The output says when.

Then, per file, longest first:

  lines     its code lines: blank lines, lines that are only a comment and
            Python's docstrings are left out
  band      its band among the language's files, or - in none
  funcs     the functions found in it
  longest   its longest function, in code lines; its name and line follow
            the file's path
  long      how many of its functions are big: in the 80th or 90th band,
            or >75 where the reference points judge
  deepest   its deepest nesting inside a function, by indentation: 1 is a
            block inside the function's body, such as an if, and 2 a block
            inside that. Indentation tracks the classical complexity
            metrics closely (Hindle et al., 2008)

--show FILE lists that file's functions instead: each one's first and last
line, its code lines, deepest nesting, band and commits, how many of the
repo's last 1000 commits (--lookback N) changed its lines, which git log -L
FIRST,LAST:FILE then lists. Its lines are followed back as git log -L
follows them, by the same diff: lines added or removed above it move it,
and a change to one of its lines, or lines removed between two of them,
changes it, so the commit that added it, or the file, counts. A rename of
the file is followed; a commit on a merged branch counts and a merge
doesn't count, as in the heatmap; and what the heatmap leaves out, the
commits of housekeeping bots (--bot NAME adds one), those in
.git-blame-ignore-revs, those recorded on the checklists and those
--exclude-commits names, counts for nothing, though its changes still move
the lines. A function the working tree changes is followed back to HEAD's
lines first, and one only the working tree has is new. The output says
what the lookback held, and why there are no counts where there are none:
a file no commit has, a repo with none, a shallow clone's edge.

Functions are found by each language's definition keyword (def, func, fn,
fun, function, and Swift's init, deinit and subscript), operators' too
(Ruby's def [], Swift's static func ==); in JavaScript and TypeScript also
as methods, and as arrow functions or function expressions that are given
a name, assigned to a member (named by its last name: send for res.send =
function ..., exports for module.exports = ...) or exported as the default
(named default); and for C, C++, Java and C#, by their shape: a type, a
name, parentheses, then a body, after any annotations (@Test, [Fact]);
and in C++ and C# also an operator, and in C++ a constructor or a
destructor with no type, and a name qualified by its class (Session::run)
at any indentation. A name is any the language allows, a word it
doesn't reserve (delete in Java), and may carry type arguments (C#'s
Get<T>, C++'s List<T>::Add, named Get and List::Add); a name in
backquotes is a name in Kotlin and Swift; and a .h or .inl file is C++
when it holds a class, a namespace, a template or a name qualified by
its class. A signature may run over
several lines, and a body may sit on its signature's line. Each
language's strings are read as it writes them (Ruby's regular
expressions, % literals and heredocs, PHP's heredocs and nowdocs, C#'s
@"...", Rust's r#"..."#, C++'s R"(...)"), with the code in an
interpolation's hole (Swift's \\(...), Kotlin's ${...}, C#'s $"{...}"),
and C's, C++'s, C#'s and Swift's #if as their preprocessor does. A
function runs to the end of its body, found by indentation (Python,
GDScript, Ruby) or by matching brackets (the rest). Files in other
languages get lines only, and the output says which.

It points at code to read; it doesn't judge it. What it gets wrong:
  - a nested function counts in its own length and in its parent's, and a
    change inside a nested function counts for it and for its parent;
  - anonymous functions and lambdas aren't functions of their own: their
    lines count in the function around them, or in none at the top level;
  - a function that doesn't start a line, such as a method in an object
    literal written on one line, isn't found;
  - shapes can catch a macro, and miss a function a macro makes; and in
    TypeScript a member typed as a function, in a type written after an =
    (as a generic's default), counts as a function;
  - a brace or a quote in a JavaScript regular expression that follows a
    closing bracket or a name (not after an operator, an arrow or a word
    such as return or typeof), can put a function's end in the wrong place
    or lose the function;
  - an arrow function that returns JSX with no brackets around it ends at
    its first line;
  - a PHP file's text outside <?php ... ?> is read as code, so a quote, a
    brace or a comment's start (#, //, /*) in its HTML can lose a function
    or put its end in the wrong place; a quote or a /* there hides a <?php
    after it, on its line or a later one, and a # or a // the code after a
    <?php on its own line, so that a heredoc there is read as code (one
    opens in PHP's code only);
  - where a function ends by indentation, a line indented less than its
    body ends it there, as a misindented end does in Ruby;
  - between #if and #else, when each branch opens a function's body its
    own way, only the last branch is read, usually the #else;
  - a C function, or a C++ one with no class or namespace before its name,
    whose name sits indented on a line of its own, under its type, isn't
    found, nor a C++ constructor written in its class when the class's name
    is in capitals (RE()), as a macro's would be;
  - nesting by indentation counts a continuation line (a call or literal
    split over lines) as deeper, except inside brackets left open;
  - --show's commits find a file's renames as the heatmap does, pairing a
    commit's removed and added files all at once, where git log -L pairs
    the one file it follows: after a file copied to two names and deleted,
    or a move of over 1000 files that edited them, the two can follow
    different files back.

Usage:
  measure.py [options] [SCOPE ...]

SCOPE is a folder or a glob, as for heatmap.py; with none, every file git
tracks. In a glob, * matches across folders too, so 'app/*.py' takes
app/sub/deep.py; and **/ matches any number of folders, none included, so
'app/**/*.py' takes app/main.py too. Use the same scope as the heatmap.
Test files are set aside as the heatmap sets them aside, by name or folder,
and Rust compiled only for tests: a file brought in only by mod declarations
that need test (#[cfg(test)] mod tests;, or one in a test module or file),
unless Cargo builds it other than as a test, code include!s it, a symlink
leads to it or a macro may declare modules in its package; one marked
#![cfg(test)], whatever it is; or a crate Cargo builds only as a test. So
they stay out of the percentiles; the output names five of each kind of the
Rust ones at most, --list-tests every test file with why, and any set aside
in doubt; --test and --not-test correct it. So are the tests inside a file,
Rust's items compiled only for tests (#[cfg(test)] on a mod tests {...}, a
fn, an impl...), which the heatmap counts in the file: the output says how
many lines and in which files, and --show which lines. --keep-tests measures
them all.
Any copy of this skill a project keeps in the repo is left out, unless a
scope names its folder. Reads the working tree's tracked files only, but for
Rust's test modules, which read a file a sparse checkout leaves out from
git's index, and --show's commits, which read the history.

Examples:
  measure.py src tests
  measure.py -C /path/to/repo app lib --show app/models/order.rb
"""

import argparse
import bisect
import heapq
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter, defaultdict, deque
from datetime import datetime

# The scope, the files left out and the tests, read the same way as heatmap.py reads them. No
# __pycache__ is written, so a run leaves the skill's folder as it was.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scoping  # noqa: E402

# A modifier is a word, which a type's word can be too, as a template's > and an attribute's [...] can be: a line that
# isn't a definition is split between them in every way, so each is read no more times than a definition holds,
# eight modifiers, sixteen annotations and a template's first seventeen >, and the time stays in step with the line.
MODIFIERS = r"(?:(?:public|private|protected|internal|static|final|abstract|synchronized|native|virtual|override|" \
            r"sealed|async|extern|inline|unsafe|partial|new|const|constexpr|explicit|friend|default|open|" \
            r"extern\s+\"s*\")\s+){0,8}"
# Per language of the C family: the words a statement starts with, so that a line starting with one holds no
# definition (not one that's also a method's modifier, as Java's synchronized; C#'s new starts more lines of
# expressions, as new Options(...) { ... }, than of definitions); and the words it reserves, which never name
# a function. Any other word can: delete names a method in Java, C and C#, await in C#, foreach in Java and C.
C_STATEMENTS = {
    "C": "return|if|for|while|switch|else|do|case|goto|sizeof",
    "C++": "return|if|for|while|switch|catch|else|do|new|throw|case|delete|goto|sizeof|try|using|namespace|"
           "co_await|co_return|co_yield",
    "Java": "return|if|for|while|switch|catch|else|do|new|throw|case|try|assert|yield|import|package",
    "C#": "return|if|for|foreach|while|switch|catch|else|do|new|throw|case|using|lock|goto|sizeof|typeof|nameof|"
          "yield|await|fixed|checked|unchecked|namespace",
}
C_RESERVED = {
    "C": "auto|break|case|char|const|continue|default|do|double|else|enum|extern|float|for|goto|if|inline|int|"
         "long|register|restrict|return|short|signed|sizeof|static|struct|switch|typedef|union|unsigned|void|"
         "volatile|while|alignas|alignof|bool|constexpr|false|nullptr|static_assert|thread_local|true|typeof|"
         "typeof_unqual|_Alignas|_Alignof|_Atomic|_BitInt|_Bool|_Complex|_Generic|_Imaginary|_Noreturn|"
         "_Static_assert|_Thread_local",
    "C++": "alignas|alignof|and|and_eq|asm|auto|bitand|bitor|bool|break|case|catch|char|char8_t|char16_t|"
           "char32_t|class|compl|concept|const|consteval|constexpr|constinit|const_cast|continue|co_await|"
           "co_return|co_yield|decltype|default|delete|do|double|dynamic_cast|else|enum|explicit|export|extern|"
           "false|float|for|friend|goto|if|inline|int|long|mutable|namespace|new|noexcept|not|not_eq|nullptr|"
           "operator|or|or_eq|private|protected|public|register|reinterpret_cast|requires|return|short|signed|"
           "sizeof|static|static_assert|static_cast|struct|switch|template|this|thread_local|throw|true|try|"
           "typedef|typeid|typename|union|unsigned|using|virtual|void|volatile|wchar_t|while|xor|xor_eq",
    "Java": "abstract|assert|boolean|break|byte|case|catch|char|class|const|continue|default|do|double|else|enum|"
            "extends|final|finally|float|for|goto|if|implements|import|instanceof|int|interface|long|native|new|"
            "package|private|protected|public|return|short|static|strictfp|super|switch|synchronized|this|throw|"
            "throws|transient|try|void|volatile|while|true|false|null|_",
    "C#": "abstract|as|base|bool|break|byte|case|catch|char|checked|class|const|continue|decimal|default|"
          "delegate|do|double|else|enum|event|explicit|extern|false|finally|fixed|float|for|foreach|goto|if|"
          "implicit|in|int|interface|internal|is|lock|long|namespace|new|null|object|operator|out|override|params|"
          "private|protected|public|readonly|ref|return|sbyte|sealed|short|sizeof|stackalloc|static|string|struct|"
          "switch|this|throw|true|try|typeof|uint|ulong|unchecked|unsafe|ushort|using|virtual|void|volatile|while",
}


def not_a_type(language):
    return r"(?!(?:%s)\b)" % C_STATEMENTS[language]


def not_a_name(language):
    return r"(?!(?:%s)(?![\w$]))" % C_RESERVED[language]


# A type is words and the punctuation of generics, arrays and pointers, or a tuple such as C#'s (int, string);
# or words around type arguments that hold a function's type in parentheses, as std::function<void(int)>.
# A line that starts with a : (not C++'s ::) or a , goes on from the one before, as a constructor's initializers
# do, or C#'s : base(...).
# The name isn't a reserved word either, as in a labelled statement (again: switch (c) {), and doesn't follow
# class, record or the like, as C#'s class Name(int id) and Java's record Point(int x) do (C's struct x *f()
# can). Each part of a name can take type arguments, as C#'s Get<T>( and C++'s SkipList<Key, Cmp>::Insert( do;
# and in C# a part is an interface's, as in IDisposable.Dispose(. Java's names can hold a $, and C#'s start
# with an @ that makes a reserved word a name.
# A word of a type is read one way only, so a line that isn't a definition fails at once, however many types
# it holds: each < opens type arguments where they close (ANGLED, which may hold spaces), and only where they
# don't is it a character of the word, as are > and the rest; one character at a time, never a run, which
# could be split in more ways than one. So type arguments holding an annotation and spaces are one word
# (Java's <T extends @Nullable Object> T last(), Map<K, @Nullable V>); and arguments that close can't be
# split for a name inside them, as a struct specialized on a function's type would be (struct S<R(P...)> {).
ANGLED = r"<(?:[^<>;{}=()]|\([^;{}()]*\)|<(?:[^<>;{}=()]|\([^;{}()]*\))*>)*>"
TYPE_ARGUMENTS = r"(?:" + ANGLED + r")?"
TYPE_WORD = r"(?:(?:[\w>\[\],.?*&:]|" + ANGLED + r"|<(?!" + ANGLED[1:] + r"))+|\([\w<>\[\],.?\s]+\))"
# Before it all, Java's annotations (@Test, @SuppressWarnings("x")) and C#'s attributes ([InlineData(1)]): their
# arguments in brackets, which may hold brackets of their own (ARGUMENTS), matched in runs up to a bracket, not each
# character a choice that Python's re keeps a step of for going back to, a hundred bytes or more.
ARGUMENTS = r"\([^()]*(?:\([^()]*\)[^()]*)*\)"
ANNOTATIONS = r"(?:@[\w.]+(?:" + ARGUMENTS + r")?\s+|\[[^\[\]()]*(?:" + ARGUMENTS + r"[^\[\]()]*)*\]\s*){0,16}"
# C++'s template <...> before a definition on its line, whatever its parameters hold (= false, enable_if(...)): up
# to its first > after which the rest is a definition, of the first seventeen.
TEMPLATE = r"(?:template\s*<[^;{}>]*(?:>[^;{}>]*){0,16}?>\s*)?"
# After the name and its (: no ; before a body's {, which may hold the whole body, as in int f() { return 1; }.
SIGNATURE_REST = r"[^;{]*(?:\{.*)?$"


def c_name(language):
    letter = r"[\w$~]" if language == "Java" else r"[\w~]"
    first = (r"@?" if language == "C#" else "") + r"(?!\d)" + letter
    return first + letter + "*" + TYPE_ARGUMENTS + r"(?:(?:::~?|\.)" + letter + "+" + TYPE_ARGUMENTS + r")*"


def c_head(language):
    return (r"^\s*(?!:(?!:)|,)" + TEMPLATE + ANNOTATIONS + not_a_type(language) + MODIFIERS + r"(?:" + TYPE_WORD +
            r"\s+)+[*&]*" + not_a_name(language) + r"(?<!\bclass )(?<!\bstruct )(?<!\brecord )(?<!\binterface )"
            r"(?<!\benum )(?<!\bunion )(" + c_name(language) + r")\s*\(")


# Java and C# also write a constructor with no modifier, so with nothing before its name.
CONSTRUCTOR = r"|^\s*" + ANNOTATIONS + r"([A-Z]\w*)\s*\(" + SIGNATURE_REST
# C# also writes a method's body as an expression after =>, after any where clause, on its own line with its ;;
# and an operator, whose name is operator and what follows it (operator ==, implicit operator Money).
CS_SHAPES = (r"^\s*" + ANNOTATIONS + MODIFIERS + r"(?:" + TYPE_WORD + r"\s+)*(operator\s*(?:[^\w\s(]+|true\b|"
             r"false\b|[\w.]+" + TYPE_ARGUMENTS + r"\??))\s*\((?:" + SIGNATURE_REST + r"|[^;]*\)\s*=>)|" +
             c_head("C#") + SIGNATURE_REST + CONSTRUCTOR + "|" + c_head("C#") + r"[^;]*\)(?:\s*where\s[^;]*?=>|\s*=>)")
JAVA_SHAPES = c_head("Java") + SIGNATURE_REST + CONSTRUCTOR


# C and C++ also put the type on the line above, with the name at the margin.
def c_shapes(language):
    return (c_head(language) + SIGNATURE_REST + r"|^" + not_a_name(language) + r"(" + c_name(language) +
            r")\s*\(" + SIGNATURE_REST)


# C++ also writes an operator (bool operator==(...), operator int(), auto operator()(...)), whose name is
# operator and what follows it, and a constructor or a destructor in its class with no type (Stats() {,
# virtual ~Rep() {), whose name isn't in capitals, as a macro that annotates a signature is; and a name that
# starts a line, at any indentation, qualified by its class or namespace (Session::Session(, Parser::parse(),
# as a constructor or destructor defined outside its class, or a function whose type is on the line above;
# with no = after it, unlike an assignment (std::tie(a, b) = ...), nor a , ending its line, as an argument's.
CPP_SHAPES = (r"^\s*" + TEMPLATE + MODIFIERS + r"(?:" + TYPE_WORD + r"\s+)*[*&]*(?:\w+" + TYPE_ARGUMENTS + r"::)*"
              r"(operator\s*(?:\(\)|[^\w\s(][^\s(]*|[A-Za-z_](?:\s*[\w:<>*&])*))\s*\(" + SIGNATURE_REST + "|" +
              c_shapes("C++") + r"|^\s*" + TEMPLATE + r"(?:(?:explicit|inline|constexpr|virtual)\s+)*" +
              not_a_type("C++") + not_a_name("C++") + r"(?![A-Z][A-Z0-9_]*\s*\()(~?[A-Za-z_]\w*)\s*\(" +
              SIGNATURE_REST + r"|^\s*" + TEMPLATE + not_a_type("C++") + r"((?!\d)\w+" + TYPE_ARGUMENTS +
              r"(?:::~?\w+" + TYPE_ARGUMENTS + r")+)\s*\((?!.*\)\s*,\s*$)[^;{=]*(?:\{.*)?$")
# A .h file is C's header or C++'s, and an .inl file C's or C++'s inline definitions: C++'s when its code holds
# what C has none of, as a class, a namespace, a template, an access label or std::; or, in code outside the
# preprocessor's lines and C23's attributes ([[gnu::...]]), a name qualified by its class, an operator's
# definition or noexcept, as definitions written out of their class are, in a namespace that the header including
# them opens (cpp_header). Those that start a line are looked for past that line's own spaces only.
CPP_IN_HEADER = re.compile(r"^[^\S\n]*(?:template\s*<|namespace(?:\s+[\w:]+)?\s*\{|(?:public|private|protected)\s*:|"
                           r"class\s+\w)|\bstd::", re.M)
# An operator's definition is the word operator whole, then (), an operator's symbols, [] or a literal's ""
# (operator==, operator""_km), or new, delete (operator new[]), co_await or an operator spelt as a word
# (operator not_eq), then its parameters; or a type's name and () (operator bool(), operator Task<int(long)>()),
# as a conversion takes no parameters. Not operator_rank(, a C function's name, a member so named, (*operator)(,
# nor one used after -> or . (s->operator = (int)x), which C++ writes only to call one (this->operator=(o)), C's tag
# (enum operator), nor a C function whose type is so named (operator lookup(int key)).
CPP_IN_CODE = re.compile(r"\w\s*::\s*~?\w|\bnoexcept\b|\boperator\b[ \t]*(?:\(\)[ \t]*\(|"
                         r"(?:[-+*/%^&|~!=<>,]+|\[\s*\]|\"\"[ \t]*\w+)[ \t]*\(|(?:(?:new|delete)(?:[ \t]*\[[ \t]*\])?|"
                         r"co_await|and|and_eq|bitand|bitor|compl|not|not_eq|or|or_eq|xor|xor_eq)[ \t]*\(|"
                         r"\w(?:[\w:<>*& \t]|\([^()]*\)){0,80}?\([ \t]*\))")
C_TAG_OPERATOR = re.compile(r"\b(?:enum|struct|union)\s+operator\b|(?:\.|->)\s*operator\b")
# What ends a C23 attribute, [[...]], or shows that a [[ opens none, as an Objective-C message's [[x y] z]: a ;
# or a brace first.
C23_ATTRIBUTE_END = re.compile(r"\]\]|[;{}]")


def without_attributes(text):
    """text without its C23 attributes, [[...]], however many lines each runs over; in one pass, since a [[ that no
    ]] closes before a ; or a brace opens none, nor does any other [[ before that."""
    kept, i, k = [], 0, 0
    while True:
        start = text.find("[[", k)
        stop = C23_ATTRIBUTE_END.search(text, start + 2) if start >= 0 else None
        if stop is None:
            break
        if stop.group() == "]]":
            kept.append(text[i:start])
            i = stop.end()
        k = stop.end()
    kept.append(text[i:])
    return "".join(kept)


# A conditional's directive, and a __cplusplus it's true without, in the skeleton, whose brackets are s:
# !defined(__cplusplus), !(defined __cplusplus), ! __cplusplus.
CONDITIONAL = re.compile(r"\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)")
NOT_CPLUSPLUS = re.compile(r"![s\s]*(?:defined[s\s]*)?__cplusplus")


def cplusplus_branch(word, condition):
    """Whether the branch an #if, #ifdef or #ifndef opens with this condition is compiled only as C++, and whether
    only as C, so that its #else is only C++: by __cplusplus, alone or with &&; not with ||."""
    if "__cplusplus" not in condition or "||" in condition:
        return False, False
    c = word == "ifndef" or bool(NOT_CPLUSPLUS.search(condition))
    return not c, c


def cpp_header(code):
    """Whether a .h or an .inl file, as C's skeleton has its lines (code), is C++'s: by CPP_IN_HEADER, or by
    CPP_IN_CODE in its code, not in a macro, which a C header can define for C++, nor in a C23 attribute, nor
    under __cplusplus to its #else or #endif, as a C header offers C++ callers its operators."""
    if CPP_IN_HEADER.search("\n".join(code)):
        return True
    kept, going_on = [], False
    frames = []  # Per #if open: whether its branch now is C++'s only, and whether its #else is.
    cpp = 0  # How many of them are C++'s only now, so that a line asks once however deep they nest.
    for line in code:
        directive = going_on or line.lstrip().startswith("#")
        going_on = directive and line.rstrip().endswith("\\")
        found = CONDITIONAL.match(line) if directive else None
        if found and found.group(1) in ("if", "ifdef", "ifndef"):
            frames.append(list(cplusplus_branch(*found.groups())))
            cpp += frames[-1][0]
        elif found and frames and found.group(1) in ("elif", "else"):
            # A branch after one that's C's only is C++'s only, as is an #elif by its own condition; and after an
            # #elif that's C's only, so is any branch after it, the #else too.
            only, c = cplusplus_branch("if", found.group(2)) if found.group(1) == "elif" else (False, False)
            now = frames[-1][1] or only
            cpp += now - frames[-1][0]
            frames[-1] = [now, frames[-1][1] or c]
        elif found and frames and found.group(1) == "endif":
            cpp -= frames.pop()[0]
        kept.append("" if directive or cpp else line)
    return bool(CPP_IN_CODE.search(C_TAG_OPERATOR.sub(" ", without_attributes("\n".join(kept)))))

# JavaScript and TypeScript: how a definition's line starts, up to the bracket that opens its parameters
# (or its type parameters). What follows the parameters then says whether it's a function (js_function).
# catch can be a method's name too, written with no space before its bracket, unlike the statement's; async
# followed by a space starts an anonymous arrow function, such as a callback's.
JS_FUNCTION = re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:async\s+)?(function)(?![\w$])\s*"
                         r"(?:\*\s*)?([\w$]+)")
JS_METHOD = re.compile(r"^\s*(?:(?:public|private|protected|static|async|readonly|override|abstract|get|set|declare|"
                       r"accessor)\s+)*(?:\*\s*)?(?!(?:if|for|while|switch|function|return|with|else|do|typeof|void|"
                       r"await|yield|new|case|import|super|instanceof)(?![\w$])|catch(?![\w$(])|async\s)"
                       r"(#?[\w$]+|\[[^\]]*\])\??\s*(?=[(<])")
# Directly in a class's body, where no statement can be, any word names a method, as an iterator's return() and
# throw() do; and in an object literal when no space comes before its bracket, unlike a statement's.
JS_ANY_METHOD = re.compile(r"^\s*(?:(?:public|private|protected|static|async|readonly|override|abstract|get|set|"
                           r"declare|accessor)\s+)*(?:\*\s*)?([\w$]+)\??\s*(?=[(<])")
# A name given a value: a variable or a class's property, typed or not; or an object literal's key. Its type's
# characters up to an = or an arrow's are matched at once, not each a choice that Python's re keeps a step of.
JS_ASSIGNED = re.compile(r"^\s*(?:export\s+)?(?:(?:const|let|var|public|private|protected|static|readonly|declare|"
                         r"override|accessor)\s+)*(#?[\w$]+)\s*(?:!\s*)?(?::(?=[^=]|=>)[^=]*(?:=>[^=]*)*)?=(?![=>])\s*")
JS_KEY = re.compile(r"^\s*([\w$]+|\[[^\]]*\])\s*:\s*")
# A function given to a member in an assignment, named by the last name (exports, for module.exports = ...);
# and an anonymous one exported as the default, named default.
JS_MEMBER = re.compile(r"^\s*(?:[\w$]+\.)+(#?[\w$]+)\s*=(?![=>])\s*")
JS_DEFAULT = re.compile(r"^\s*export\s+default\s+")
# A declaration typed over several lines, whose = comes after its type (js_after_type).
JS_TYPED = re.compile(r"^\s*(?:export\s+)?(?:(?:const|let|var|public|private|protected|static|readonly|declare|"
                      r"override|accessor)\s+)+(#?[\w$]+)\s*(?:[?!]\s*)?:\s*")
# What's assigned: a function written out (its keyword, then an optional * and name), an arrow with one
# bare parameter, or a named function wrapped in a call, such as React.memo(function Card(...) {...}).
# The keyword is a whole word: functional and functionName are names.
JS_EXPRESSION = re.compile(r"(?:async\s+)?function(?![\w$])\s*\*?\s*[\w$]*\s*")
JS_ONE_PARAMETER = re.compile(r"(?:async\s+)?[\w$]+\s*=>")
JS_WRAPPED = re.compile(r"[\w.$]+\s*(?:<[^<>()]*>)?\(\s*(?=function(?![\w$])\s*(?:\*\s*)?[\w$]+\s*[(<])")
# A type that goes on past the end of its line (read from its last twelve characters): one that ends the
# line with an operator, an open bracket or an arrow, or that the next line goes on with a union, an
# intersection, a chain or a conditional's ? or :.
TYPE_GOES_ON = re.compile(r"(?:[|&:?.,<(\[{]|=>|\b(?:extends|keyof|typeof|is|as|in))$")
TYPE_GOES_ON_NEXT = re.compile(r"\s*[|&.?:]")
# A statement that declares a type, whose braces hold its members.
JS_TYPE_STATEMENT = re.compile(r"(?:export\s+)?(?:declare\s+)?(?:type|interface)\b")
# A line that is only an object literal's key and its :, as before the { of an object nested in another.
JS_KEY_ONLY = re.compile(r"\s*(?:[\w$]+|\[[^\]]*\]|\"s*\"|'s*')\s*(?:\?\s*)?:$")
# How far a parameter list or a return type may run: a component's destructured props, with their types, can
# take dozens of lines.
SIGNATURE_LINES = 200


# A file's brackets, worked out once per file (brackets_of).
BRACKETS = {"code": None}
BRACKET = re.compile(r"[()\[\]{}]")


def brackets_of(code):
    """The file's brackets: where each opening one closes; those left open at the start of each line, as
    a linked stack ((line, column, bracket), the rest), so that each line keeps its own without a copy;
    and how many more brackets each line opens than it closes, so a scan can pass a line whole. A closing
    bracket closes the innermost one open, whichever kind it is."""
    if BRACKETS["code"] is not code:
        stacks, closes, net, stack = [], {}, [], None
        for k, line in enumerate(code):
            stacks.append(stack)
            change = 0
            for found in BRACKET.finditer(line):
                if found.group() in OPEN:
                    stack = ((k, found.start(), found.group()), stack)
                    change += 1
                else:
                    change -= 1
                    if stack is not None:
                        closes[stack[0][:2]] = (k, found.end())
                        stack = stack[1]
            net.append(change)
        BRACKETS.clear()
        BRACKETS.update(code=code, stacks=stacks, closes=closes, net=net)
    return BRACKETS


def angle_counts(code):
    """Each line's count of opening and of closing brackets, angle brackets included but not an arrow's >,
    for scanning TypeScript's types and generics; worked out once per file, when first needed."""
    brackets = brackets_of(code)
    if "counts" not in brackets:
        brackets["counts"] = [(sum(line.count(c) for c in "([{<"),
                               sum(line.count(c) for c in ")]}>") - line.count("=>")) for line in code]
    return brackets["counts"]


def js_close(code, i, j, limit):
    """Where the bracket at code[i][j] closes: its line and the column after it, or None if it doesn't
    within limit lines. At a <, angle brackets count too, but not an arrow's >."""
    if code[i][j] != "<":
        end = brackets_of(code)["closes"].get((i, j))
        return end if end and end[0] - i < limit else None
    counts = angle_counts(code)
    depth = 0
    for k in range(i, min(len(code), i + limit)):
        opening, closing = counts[k]
        if k > i and closing < depth:  # It can't close in this line.
            depth += opening - closing
            continue
        line = code[k]
        for col in range(j if k == i else 0, len(line)):
            c = line[col]
            if c in OPEN or c == "<":
                depth += 1
            elif c in CLOSE or (c == ">" and line[col - 1:col] != "="):
                depth -= 1
                if depth <= 0:
                    return k, col + 1
    return None


NOT_SPACE = re.compile(r"\S")


def js_next(code, i, j, limit=3):
    """The line and column of the first character from code[i][j] on that isn't a space, or None; read from there,
    not from the line's start, so many calls on one long line stay quick."""
    for k in range(i, min(len(code), i + limit)):
        found = NOT_SPACE.search(code[k], j if k == i else 0)
        if found:
            return k, found.start()
    return None


def js_tail(code, k, col, want):
    """Where a function's body starts, if the parameter list that closed at code[k][col] is a function's:
    after an optional return type, the { of a method's body, or the => of an arrow function, on the same
    line or opening the next. None if something else comes first: a ; ends a declaration, a , or a
    closing bracket an argument or a parameter typed as a function, and a return type that's whole at the
    end of its line an overload or an abstract method, where nothing follows to say so. A { just after
    the type's :, a | or an & or the word is opens an object type, not the body."""
    typed, depth, previous, word = False, 0, "", ""
    counts = angle_counts(code)
    for i in range(k, min(len(code), k + SIGNATURE_LINES)):
        line = code[i]
        if i > k and typed and 0 < depth and counts[i][1] < depth:  # Inside the type's brackets throughout.
            depth += counts[i][0] - counts[i][1]
            last = line.rstrip()
            previous = last[-1:] or previous
            word = re.search(r"(?<![\w$])[\w$]*$", last).group(0)
            continue
        gap = True
        for j in range(col if i == k else 0, len(line)):
            c = line[j]
            if c.isspace():
                gap = True
                continue
            if not typed:
                if c != ":":
                    return (i, j) if line.startswith(want, j) else None
                typed = True
            elif depth == 0 and line.startswith(want, j) and not (c == "{" and (previous in ":|&" or word == "is")):
                return i, j
            elif line.startswith("=>", j) or line[j - 1:j + 1] == "=>":  # A function type's arrow.
                pass
            elif c in "([{<":
                depth += 1
            elif c in ")]}>":
                depth -= 1
                if depth < 0:
                    return None
            elif depth == 0 and c in ";,=":
                return None
            # The word just before, which a space may separate from what follows.
            letter = c.isalnum() or c in "_$"
            word = (word + c if word and not gap else c) if letter else ""
            previous, gap = c, False
        if typed and depth == 0 and not TYPE_GOES_ON.search(line.rstrip()[-12:]):
            following = next((n for n in range(i + 1, min(len(code), i + 20)) if code[n].strip()), None)
            if following is None:
                return None
            start = len(code[following]) - len(code[following].lstrip())
            if code[following].startswith(want, start):
                return following, start
            if not TYPE_GOES_ON_NEXT.match(code[following]):
                return None
    return None


def js_signature(code, i, j, want, call=True):
    """Where the body starts of a function whose parameters open at code[i][j], or its type parameters
    at a <; None if they aren't a function's. They have to close, and a body or an arrow follow
    (js_tail). Where the line could start a call (call), a list left open at its end must end the way a
    parameter list split over lines does, so a call with a callback (it(..., () => {) isn't followed to
    its end."""
    line = code[i].rstrip()
    end = js_close(code, i, j, SIGNATURE_LINES)
    if call and (end is None or end[0] != i):
        if not (line.endswith(("(", ",", "<", "[", "|", "&")) or
                (line.endswith("{") and line[:-1].rstrip().endswith(("(", ",", ":")))):
            return None
    if code[i][j] == "<":
        if end is None:
            return None
        at = js_next(code, end[0], end[1])
        if at is None or code[at[0]][at[1]] != "(":
            return None
        i, j = at
        end = js_close(code, i, j, SIGNATURE_LINES)
    return js_tail(code, end[0], end[1], want) if end else None


def js_in_braces(code, i):
    """Whether line i starts in braces, or in no brackets, as an object literal's key or a class's property
    does; not in parentheses or square brackets, as a parameter or a tuple's member does."""
    depth = 0
    for k in range(i - 1, max(-1, i - 200), -1):
        for c in reversed(code[k]):
            if c in CLOSE:
                depth += 1
            elif c in OPEN:
                depth -= 1
                if depth < 0:
                    return c == "{"
    return True


def js_opener(code, i, col):
    """The innermost bracket left open before code[i][col], as its line, column and character; None at the
    top level."""
    stack = brackets_of(code)["stacks"][i]
    for at, c in enumerate(code[i][:col]):
        if c in OPEN:
            stack = ((i, at, c), stack)
        elif c in CLOSE and stack is not None:
            stack = stack[1]
    return stack[0] if stack is not None else None


def js_in_object(code, i, col=0, depth=0):
    """Whether code[i][col] is inside an object literal, where a key's value can be a function: in braces
    opened after one of = ( , [ { ?, after return or export default, or after a ternary's : that starts
    its line. Not in an interface, a type, a class's body, a block or a parameter list, where a name typed
    as a function is a type. Braces opened after a key's : are an object literal's only if that key is in
    one. Worked out once per brace, however many lines it holds, as its line can be long."""
    opener = js_opener(code, i, col)
    if opener is None or opener[2] != "{":
        return False
    known = brackets_of(code).setdefault("objects", {})
    if (opener, depth) not in known:
        known[opener, depth] = js_object_brace(code, opener[0], opener[1], depth)
    return known[opener, depth]


def js_object_brace(code, k, at, depth):
    """Whether the brace at code[k][at] opens an object literal, as js_in_object asks."""
    before = code[k][:at].rstrip() or next((line.rstrip() for line in reversed(code[max(0, k - 20):k])
                                           if line.strip()), "")
    if re.search(r"\b(?:interface|class|enum|namespace|declare)\b|^\s*(?:export\s+)?type\b", before):
        return False
    if JS_KEY_ONLY.match(before):
        return depth < 8 and js_in_object(code, k, at, depth + 1)
    if not (before.strip() == ":" or re.search(r"(?:[=(,\[{?]|\|\||&&|\breturn|\bexport\s+default)$", before)) \
            or before.endswith("=>"):
        return False
    # Braces at the top level whose statement is a type or an interface hold its members, as after the > = of
    # generics split over lines, or the ? of a conditional type.
    return js_opener(code, k, at) is not None or not JS_TYPE_STATEMENT.match(js_statement(code, k, 0))


def js_statement(code, k, width):
    """The first line of the statement that line k is part of, at an indentation of width or less: the
    nearest line at or above it, indented no deeper, that starts with something other than a closing
    bracket or an operator."""
    for n in range(k, max(-1, k - 200), -1):
        line = code[n]
        start = line.lstrip()
        if start and len(line) - len(start) <= width and start[0] not in ">)]}?:|&=.,":
            return line
    return ""


def js_after_type(code, i, j):
    """Where the value starts that follows a type running from code[i][j] on, over several lines if need be:
    just after its =. None if the type ends some other way, as a declaration with no value does: with a ;,
    or at the end of a line it doesn't go on from."""
    depth = 0
    counts = angle_counts(code)
    for k in range(i, min(len(code), i + 40)):
        line = code[k]
        if k > i and 0 < depth and counts[k][1] < depth:  # Inside the type's brackets throughout.
            depth += counts[k][0] - counts[k][1]
            continue
        for col in range(j if k == i else 0, len(line)):
            c = line[col]
            if line.startswith("=>", col) or line[col - 1:col + 1] == "=>":  # A function type's arrow.
                continue
            if c in "([{<":
                depth += 1
            elif c in ")]}>":
                depth -= 1
                if depth < 0:
                    return None
            elif depth == 0 and c in ";,=":
                return (k, col + 1) if c == "=" and line[col + 1:col + 2] != "=" else None
        if depth == 0 and line[j if k == i else 0:].strip() and not TYPE_GOES_ON.search(line.rstrip()[-12:]):
            following = next((n for n in range(k + 1, min(len(code), k + 20)) if code[n].strip()), None)
            if following is None or not re.match(r"\s*(?:[|&.]|=(?![=>]))", code[following]):
                return None
    return None


def js_expression(code, i, j):
    """Where the body starts of the function written out from its keyword at code[i][j] on, or None."""
    keyword = JS_EXPRESSION.match(code[i], j)
    at = js_next(code, i, keyword.end()) if keyword else None
    return js_signature(code, at[0], at[1], "{", call=False) if at and code[at[0]][at[1]] in "(<" else None


def js_value(code, i, j):
    """Where the body starts, if the value given from code[i][j] on (or from the next line) is a
    function; else None."""
    at = js_next(code, i, j)
    if at is None:
        return None
    k, j = at
    value = code[k][j:]
    if JS_EXPRESSION.match(value):
        return js_expression(code, k, j)
    if JS_ONE_PARAMETER.match(value):
        return k, j
    wrapped = JS_WRAPPED.match(value)
    if wrapped:
        return js_expression(code, k, j + wrapped.end())
    if re.match(r"async\b", value):
        at = js_next(code, k, j + len("async"))
        if at is None:
            return None
        k, j = at
    return js_signature(code, k, j, "=>") if code[k][j] in "(<" else None


def js_function(code, i):
    """The name of the function a JavaScript or TypeScript definition starts at line i, and where its body
    is looked for from, as a line and a column; or None. A function declaration is one by its keyword, a
    method by a body after its parameters, and a name given a value when that value is a function."""
    match = JS_FUNCTION.match(code[i])
    if match:
        body = js_expression(code, i, match.start(1))
        return (match.group(2), body) if body else None
    match = JS_METHOD.match(code[i])
    if not match:
        match = JS_ANY_METHOD.match(code[i])
        match = match if match and (js_in_class(code, i) or (
            code[i][match.end(1):match.end(1) + 1] in "(<" and js_in_object(code, i))) else None
    if match:
        body = js_signature(code, i, match.end(), "{") if not (match.group(1) == "catch" and js_after_try(code, i)) \
            else None
        return (match.group(1), body) if body else None
    match = JS_DEFAULT.match(code[i])
    if match:
        body = js_value(code, i, match.end())
        return ("default", body) if body else None
    match = JS_ASSIGNED.match(code[i]) or JS_MEMBER.match(code[i])
    body = js_value(code, i, match.end()) if match else None
    if body:
        return match.group(1), body
    match = JS_TYPED.match(code[i])
    at = js_after_type(code, i, match.end()) if match else None
    body = js_value(code, at[0], at[1]) if at else None
    if body and js_in_braces(code, i):  # Not a parameter's default value.
        return match.group(1), body
    # A key given a function is an object literal's; elsewhere, as in an interface, a class's body or a
    # parameter list, a name typed as a function is a type, and so is one whose type ends with a ;.
    match = JS_KEY.match(code[i])
    if match and not code[i].rstrip().endswith(";"):
        body = js_value(code, i, match.end())
        if body and not code[body[0]][body[1]:].rstrip().endswith(";") and js_in_object(code, i):
            return match.group(1), body
        # In a class's body, the name and its type are a property's, as after a modifier (JS_TYPED).
        at = js_after_type(code, i, match.end()) if js_in_class(code, i) else None
        body = js_value(code, at[0], at[1]) if at else None
        if body:
            return match.group(1), body
    return None


def js_after_try(code, i):
    """Whether line i follows the end of a try's block, so a catch( that starts it is the statement's, written
    on its own line, and not a method named catch."""
    k = next((n for n in range(i - 1, max(-1, i - 20), -1) if code[n].strip()), None)
    if k is None or not code[k].rstrip().endswith("}"):
        return False
    opener = js_opener(code, k, len(code[k].rstrip()) - 1)
    if opener is None or opener[2] != "{":
        return False
    before = code[opener[0]][:opener[1]].rstrip() or next(
        (line.rstrip() for line in reversed(code[max(0, opener[0] - 20):opener[0]]) if line.strip()), "")
    return bool(re.search(r"(?<![\w$.])try$", before))


def js_in_class(code, i):
    """Whether line i starts directly in a class's body: in braces that a class's declaration opens. Worked out
    once per brace, as for js_in_object."""
    opener = js_opener(code, i, 0)
    if opener is None or opener[2] != "{":
        return False
    known = brackets_of(code).setdefault("classes", {})
    if opener not in known:
        line = code[opener[0]]
        known[opener] = bool(re.search(r"\bclass\b", js_statement(code, opener[0], len(line) - len(line.lstrip()))))
    return known[opener]


# Per language: its extensions, how a definition's line looks (the name is
# whichever group matched; or, for JavaScript and TypeScript, a function that
# reads the lines), how its body ends, its comment markers, and its quotes:
# "char" when ' quotes one character (so a lone ' is something else, such as
# a Rust lifetime), "spans" when a quoted string can run over lines, "regex"
# when a / can open a regular expression.
LANGUAGES = [
    ("Python", ".py", r"^\s*(?:async\s+)?def\s+(\w+)", "indent", "#", ""),
    ("GDScript", ".gd", r"^\s*(?:static\s+)?func\s+(\w+)", "indent", "#", "spans"),
    # A def after a word, as private def, with a receiver (self., @@cache.) and an operator's name ([], <<). A
    # name can hold any character past ASCII (def ❤).
    ("Ruby", ".rb", r"^\s*(?:[a-z_]\w*\s+)*def\s+(?:(?:self|@@?\w+|[A-Za-z_][\w:]*)\s*\.\s*)?"
     r"((?:[^\W\d]|[^\x00-\x7f])[\w\x80-\U0010ffff]*[?!=]?|"
     r"\[\]=?|<=>|===?|=~|!=|!~|<<|>>|<=|>=|\*\*|[+\-~!]@?|[*/%<>^&|`])", "end", "#", "ruby"),
    ("JavaScript", ".js .jsx .mjs .cjs", js_function, "brackets", "// /*", "regex"),
    ("TypeScript", ".ts .tsx .mts .cts", js_function, "brackets", "// /*", "regex"),
    ("Vue", ".vue .svelte", js_function, "brackets", "// /*", "regex"),
    ("PHP", ".php", r"^\s*(?:(?:abstract|final|public|private|protected|static)\s+)*function\s+(?:&\s*)?(\w+)",
     "brackets", "// /* #", "spans"),
    ("Go", ".go", r"^func\s+(?:\([^)]*\)\s*)?(\w+)", "brackets", "// /*", "char"),
    # pub(crate) and pub(in path), and a raw name such as r#match, named match.
    ("Rust", ".rs", r"^\s*(?:pub(?:\([\w:\s]+\))?\s+)?(?:(?:default|const|async|unsafe|safe|extern\s+\"\w+\")\s+)*"
     r"fn\s+(?:r#)?(\w+)", "brackets", "// /*", "char"),
    # After annotations (@Test) and modifiers, not a fun interface, which is an interface; maybe with a receiver
    # (Map<K, V>.f) and a name in backquotes (`returns 200`).
    ("Kotlin", ".kt .kts", r"^\s*(?:(?:public|private|protected|internal|override|open|abstract|final|suspend|"
     r"inline|operator|infix|tailrec|external|actual|expect)\s+|@[\w.:]+(?:" + ARGUMENTS + r")?\s*)*"
     r"fun\s+(?!interface\b)(?:<[^>]*>\s*)?(?:[\w.]+(?:<[^()=]*>)?\??\.)?(\w+|`[^`]+`)", "brackets", "// /*",
     "char"),
    # Swift's declaration modifiers, some with a word in brackets (private(set), nonisolated(unsafe)), and its
    # attributes (@MainActor, @available(...)).
    ("Swift", ".swift", r"^\s*(?:(?:(?:open|public|package|internal|fileprivate|private|static|class|override|final|"
     r"required|convenience|mutating|nonmutating|consuming|borrowing|__consuming|nonisolated|isolated|"
     r"distributed|dynamic|optional|prefix|postfix|infix|lazy|weak|unowned)(?:\(\w+\))?|"
     r"@\w+(?:" + ARGUMENTS + r")?)\s+)*"
     r"(?:func\s+(\w+|`[^`]+`|[^\s\w(`]+(?=\s*[(<]))|(init)[?!]?\s*[(<]|(deinit)\b|(subscript)\s*[(<])",
     "brackets", "// /*", ""),
    ("Java", ".java", JAVA_SHAPES, "brackets", "// /*", "char"),
    ("C#", ".cs", CS_SHAPES, "brackets", "// /*", "char"),
    # C++'s templates' and inline definitions (.ipp, .tpp, .tcc, .txx) and modules (.ixx, .cppm) too; an .inl, as
    # a .h, is C's or C++'s by what it holds.
    ("C", ".c .h .inl", c_shapes("C"), "brackets", "// /*", "char"),
    ("C++", ".cpp .cc .cxx .c++ .hpp .hh .hxx .h++ .ipp .tpp .tcc .txx .ixx .cppm", CPP_SHAPES, "brackets", "// /*",
     "char"),
]
BY_EXTENSION = dict((ext, lang) for lang in LANGUAGES for ext in lang[1].split())
OPEN, CLOSE = "([{", ")]}"
# The reference points in the catalogue's Measuring section (smells.md), in code lines: over the first is
# worth a closer look, over the second big. The first is the floor for the bands too: nothing at or below it
# is in one, however the codebase compares.
REFERENCE = {"file": (220, 440), "function": (45, 75)}
PERCENTS = (70, 80, 90)
BIG = set(["80th", "90th"] + [">%d" % strong for _, strong in REFERENCE.values()])
# An operator that an expression goes on after, at the end of a line (read from its last three characters),
# or before, at the start of the next (goes_on). Not a ++ or a --; and a *, /, %, > or ? only after a space,
# unlike a JSX tag's >, a regular expression's closing / or a nullable type's ? (as T?). At the start of a
# line, a > goes on as a comparison does, or closes a type's < left open, as in x as Array<...> split over
# lines.
GOES_ON = re.compile(r"(?:=>?|\|\||&&|\?\?|[:<]|(?<![+-])[+-]|\s[*/%>?])$")
GOES_ON_NEXT = re.compile(r"\s*(?:\|\||&&|\?\?|\?(?!\.)|:|\.(?!\.)|[+-](?![+-])|[|&*%>])")
# The words after which a / opens a regular expression, since only an expression can follow them; as whole
# words, not a member's name such as x.in.
REGEX_AFTER = re.compile(r"(?<![\w$.])(?:return|case|typeof|void|delete|throw|new|await|yield|in|of|do|else)$")
# A JavaScript regular expression: from / to /, past escapes and the / in a class such as [/] (regex_end). Its
# characters up to a /, a class's [ or a \ the line ends with; and a class.
REGEX_RUN = re.compile(r"(?:[^/\\\[]+|\\.)*")  # In runs; and a class's, past its ], at once.
REGEX_CLASS = re.compile(r"\[(?=((?:[^\]\\]+|\\.)*))\1\]")
# A Python statement that is only a string, as a docstring is: documentation, so not a code line.
DOCSTRING = re.compile(r"""\s*[rRuUbBfF]{0,2}("{3}|'{3}|"|')""")


# A character literal, its escape as long as it may be ('\u{1F600}', '\x7f', '\0'), where ' quotes one.
CHARACTER = re.compile(r"'(?:\\(?:u\{[0-9a-fA-F]{1,6}\}|x[0-9a-fA-F]{1,2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|"
                       r"[0-7]{1,3}|.)|[^\\'])'")
# Per language, strings with no escapes, which can hold quotes and run over lines: how one opens, and its
# closing text. C#'s verbatim @"..." (where "" is a quote, and which with a $ has holes, as $"..." has), Rust's
# r"..." and r#"..."# (and br"...", cr"..."), C++'s R"x(...)x", Swift's #"..."# (where an escape is written \#,
# as \#" for a quote).
RAW_STRING = {
    "C#": (re.compile(r'(?:\$+@|@\$*)"'), lambda opened: '"'),
    "Rust": (re.compile(r'[bc]?r(#*)"'), lambda opened: '"' + opened.group(1)),
    "C++": (re.compile(r'(?:u8|[uUL])?R"([^()\\\s]{0,16})\('), lambda opened: ")" + opened.group(1) + '"'),
    "Swift": (re.compile(r'(#+)("""|")'), lambda opened: opened.group(2) + opened.group(1)),
}
# Per language, the quotes of a string read as the others are, holes and all, but with no escapes, so that a \
# before its closing quote is a \: Go's `...`, Kotlin's """...""" and C#'s raw """...""" (or """"..."""", which
# can hold """: it closes with as many quotes as it opens with).
NO_ESCAPES = {"Go": "`", "Kotlin": '"""', "C#": '"""'}
# Per language, a preprocessor directive's line and its word, and whether it goes on after a \ at the end.
PREPROCESSED = {
    "C": (re.compile(r"\s*#\s*(\w*)"), True),
    "C++": (re.compile(r"\s*#\s*(\w*)"), True),
    "C#": (re.compile(r"\s*#\s*(if|elif|else|endif|region|endregion|define|undef|pragma|nullable|line|error|"
                      r"warning)\b"), False),
    "Swift": (re.compile(r"\s*#(if|elseif|else|endif)\b"), False),
}
BRACKETS_IN = re.compile(r"[()\[\]{}]")
# The languages whose block comments nest: /* a /* b */ c */ is one comment.
NESTING_COMMENTS = ("Rust", "Swift", "Kotlin")


def preprocessed(lines, code, began_inside, directive, continues):
    """The skeleton's lines with the preprocessor read: a directive's own brackets don't count, nor do those
    of a conditional's earlier branches when a branch leaves brackets open, as when each branch opens a
    function's body its own way: the last branch is read, usually the #else that a build takes when it
    names no platform, and the lines of those before it are set aside (began_inside), so no function is
    found twice. A branch that's balanced keeps the others, as alternatives written in full. After #if 0
    or #if false, the next branch counts instead. A bracket that doesn't count becomes an s, so its line
    stays a code line."""
    # The lines read so far, outside any branch set aside or skipped, and the brackets they open less those they
    # close, as a running sum; each #if's frame keeps where in them its branch began and the sum there, so a
    # branch's balance is the sum since then, however many #ifs are open. Setting a branch aside takes its
    # balance off the running sum, and so off every frame around it.
    result, frames, going_on, read, running, skipping = [], [], False, [], 0, 0
    for i, line in enumerate(lines):
        found = directive.match(line) if going_on or not began_inside[i] else None
        if going_on or found:
            word = found.group(1) if found and not going_on else ""
            going_on = continues and line.rstrip().endswith("\\")
            if word in ("if", "ifdef", "ifndef"):
                zero = line.split(word, 1)[1].strip() in ("0", "false")
                frames.append({"skip": zero, "counting": not zero, "zero": zero, "from": len(read), "sum": running})
                skipping += zero
            elif word in ("elif", "elseif", "else") and frames:
                frame = frames[-1]
                if frame["zero"]:
                    frame.update(zero=False, skip=False, counting=True, sum=running)
                    frame["from"] = len(read)
                    skipping -= 1
                elif frame["counting"] and running != frame["sum"]:  # Set the branch aside, and read the next.
                    for k in read[frame["from"]:]:
                        result[k] = BRACKETS_IN.sub("s", code[k])
                        began_inside[k] = True
                    running, frame["from"] = frame["sum"], len(read)
                elif frame["counting"]:  # Balanced: the others are alternatives written in full.
                    frame.update(counting=False)
            elif word == "endif" and frames:
                skipping -= frames.pop()["skip"]
            result.append(BRACKETS_IN.sub("s", code[i]))
        elif skipping:
            result.append(BRACKETS_IN.sub("s", code[i]))
            began_inside[i] = True
        else:
            running += sum(code[i].count(c) for c in OPEN) - sum(code[i].count(c) for c in CLOSE)
            read.append(i)
            result.append(code[i])
    return result


def string_holes(language, quotes, quote, line, at):
    """What opens an interpolation's hole in a string that opens with quote at line[at]; or None. In C#, as
    many braces as there are $s before it: one after $ ($"...{x}..."), two after $$, which a raw string can
    open with so that one is a brace."""
    if quote == "`" and quotes == "regex":
        return "${"
    if quote.startswith('"'):
        if language == "Kotlin":
            return "${"
        if language == "Swift":
            return "\\("
        if language == "C#":
            dollars = 0
            while dollars < at and line[at - dollars - 1] == "$":
                dollars += 1
            return "{" * dollars or None
    return None


# A run of quotes, as opens C#'s raw string; and of #s, as opens Swift's.
QUOTES, HASHES = re.compile(r'"+'), re.compile(r"#+")
# What may start something outside a string or a comment, in any language: a comment's start (# or /), a quote, a
# raw string's start ($ @ #, or b c r R u U L at the start of a word) or a regular expression's; a letter after a
# word's character, a $ or an @ starts none. In Rust, an @ before a raw string is a macro's token or a binding's
# (@r"...", as inline snapshots write), so the string opens there. In PHP, a ? before a >, which closes PHP's code,
# and a < before << or ?, which can open a heredoc or PHP's code, too. What comes before it starts nothing and is
# copied at once. It's searched for, rather than what's before it matched by a repeat, of which Python's re keeps a
# step for going back to at each choice, a hundred bytes or more: a line of words made one at each b after a letter.
MAY_START = re.compile(r"[/#\"'`$@bcrRuUL](?<![\w$@][bcrRuUL])")
MAY_START_RUST = re.compile(r"[/#\"'`$@bcrRuUL](?<![\w$][bcrRuUL])")
MAY_START_PHP = re.compile(r"[/#\"'`$@bcrRuUL<?](?<![\w$@][bcrRuUL])(?:(?<!\?)|(?=>))(?:(?<!<)|(?=<<|\?))")
GLUED, GLUED_RUST = re.compile(r"[\w$@]"), re.compile(r"[\w$]")
# PHP's heredoc and nowdoc: <<<ID, <<<"ID" or <<<'ID' at the end of a line, whose text is the lines after it up to
# the first that starts with ID, after any spaces or tabs and before no character a name can hold, as PHP 7.3 and
# later end one: indented or not, and with code after it on its line (ID;, ID), ...). A name is letters, digits,
# _ and any character past ASCII, not starting with a digit. A heredoc's holes, {$...} and ${...}, are code, over
# lines too, where a line that starts with ID ends nothing; a nowdoc ('ID') has none. Its text runs to a hole, past
# its escapes (\{$x} is no hole): what may stop it is searched for, not each character read in turn.
PHP_NAME = r"(?![0-9])[0-9A-Za-z_\x80-\U0010ffff]+"  # One class: a character past ASCII can't match two ways.
PHP_HEREDOC = re.compile(r"<<<[ \t]*(?:(%s)|'(%s)'|\"(%s)\")\r?$" % (PHP_NAME, PHP_NAME, PHP_NAME))
PHP_LEADING_NAME = re.compile(r"[ \t]*([0-9A-Za-z_\x80-\U0010ffff]+)")
PHP_HOLES = ("{$", "${")
LESS_THANS = re.compile(r"<+")
PHP_TEXT_STOP = re.compile(r"\\|\{\$|\$\{")
# PHP's code opens with <?php, in any case, before a space or the line's end, or with <?=, and closes with ?>, which
# ends a line comment too; around it is HTML, where no heredoc opens. A bare <? opens it only where PHP's
# short_open_tag is on, which its recommended settings turn off: it isn't read as an opening, so a heredoc in code
# after one is read as code, as before.
PHP_OPEN = re.compile(r"<\?(?:=|php(?=\s|$))", re.I)


def php_code_after(line, i, code):
    """Whether PHP's code goes on at the end of a line whose line comment starts at line[i], code being whether it
    did there: a ?> in the comment ends it and the code, and an opening tag after that starts the code again."""
    while True:
        if code:
            at = line.find("?>", i)
            if at < 0:
                return True
            i, code = at + 2, False
        else:
            found = PHP_OPEN.search(line, i)
            if not found:
                return False
            i, code = found.end(), True


def php_heredoc(lines, k, i, starts):
    """The name of the PHP heredoc or nowdoc that opens at lines[k][i], and whether it's a nowdoc; or None if none
    opens there, or no line after it starts with its name, as then PHP doesn't compile it and its text is read as
    code, losing no function. starts holds the lines by the name each starts with, read once per file, when first
    asked."""
    opened = PHP_HEREDOC.match(lines[k], i)
    if not opened:
        return None
    if not starts:
        for j, line in enumerate(lines):
            found = PHP_LEADING_NAME.match(line)
            starts.setdefault(found.group(1) if found else None, []).append(j)
    name = next(name for name in opened.groups() if name)
    closing = starts.get(name, [])
    return (name, bool(opened.group(2))) if bisect.bisect_right(closing, k) < len(closing) else None


def skeleton(lines, comments, quotes, attributes=False, language=None):
    """Each line with its comments taken out and its strings' insides turned to "s", so brackets
    and code lines can be counted; and whether the line began inside a string or comment. With
    attributes, #[ opens an attribute, as in PHP 8, not a comment. The language adds its own strings
    (RAW_STRING) and, for C, C++, C# and Swift, its preprocessor (preprocessed)."""
    markers = comments.split()
    char_quote = quotes == "char"
    out, began_inside = [], []
    state = None  # Inside: a block comment ("*/"), or a string (its closing quote).
    nested = 0  # In a block comment, how many comments inside it are open, where they nest.
    nests = language in NESTING_COMMENTS
    raw = None  # Inside a string with no escapes: its closing text.
    raw_escape = None  # In Swift's, its escape: \# for "#, made once, not again for each character in it.
    # An interpolation's hole in a string is code, up to the bracket that matches its own, and can hold strings
    # of its own: JavaScript's template literal's ${...}, Kotlin's "${...}", Swift's "\(...)", C#'s $"{...}".
    # Per hole still open: how many of its brackets are open inside it, its brackets, and the string it's in
    # (state, holes and raw, as they were).
    templates = []
    holes = None  # In a string with holes: what opens one (string_holes).
    opens_raw = RAW_STRING.get(language)
    may_start, glued = (MAY_START_RUST, GLUED_RUST) if language == "Rust" else \
        (MAY_START_PHP, GLUED) if language == "PHP" else (MAY_START, GLUED)
    starts = {}  # PHP's lines by the name each starts with, for php_heredoc.
    in_php = False  # In PHP's code, which a file starts outside of, not in HTML around it.
    for n, line in enumerate(lines):
        began_inside.append(state is not None or bool(templates) or raw is not None)
        code = []
        i = 0
        close = None  # In a block comment, where the next */ on the line is (-1 for none), until it's passed.
        ends = {}  # What regex_end has read of the line's regular expressions.
        closing = PHP_LEADING_NAME.match(line) if state and state[0] == "\n" else None
        if closing and closing.group(1) == state[1:]:  # A PHP heredoc's end, outside its holes: code after it.
            code.append("s" * (closing.end() - 1) + '"')
            i, state, holes = closing.end(), None, None
        while i < len(line):
            plain = i  # Where the characters that start nothing, from i, end.
            if state is None and raw is None and not templates:
                next_start = may_start.search(line, i)
                plain = next_start.start() if next_start else len(line)
            if plain > i:  # They're copied at once.
                code.append(line[i:plain])
                i = plain
            elif holes == "{" and (line.startswith("{{", i) or line.startswith("}}", i)):
                code.append("ss")  # C#'s brace written twice is a brace.
                i += 2
            elif holes and line.startswith(holes, i):
                opener = next(h for h in holes if line.startswith(h, i)) if holes == PHP_HOLES else holes
                bracket = "{" if opener == "{$" else opener[-1]  # PHP's {$x}, whose $ is the code's.
                code.append("s" * len(opener))  # The hole's own brackets aren't the code's.
                templates.append([0, bracket, ")" if bracket == "(" else "}", state, holes, raw])
                i, state, holes, raw = i + len(opener), None, None, None
            elif raw is not None:
                if raw == '"' and language == "C#" and line.startswith('""', i):  # A verbatim string's quote.
                    code.append("ss")
                    i += 2
                elif language == "Swift" and line.startswith(raw_escape, i):  # An escape, as \#".
                    escape = len(raw_escape) + 1
                    code.append("s" * escape)
                    i += escape
                elif line.startswith(raw, i):
                    code.append('"')
                    i, raw, holes = i + len(raw), None, None
                else:
                    code.append("s")
                    i += 1
            elif state == "*/":
                if close is None or 0 <= close < i:
                    close = line.find("*/", i)
                end = close
                # A comment inside it, which closes first; one that starts before the */ is read, as a compiler
                # reads from the left, so /*/ opens one.
                inner = line.find("/*", i, end + 1 if end >= 0 else len(line)) if nests else -1
                if inner >= 0:
                    i, nested = inner + 2, nested + 1
                elif end < 0:
                    break
                elif nested:
                    i, nested = end + 2, nested - 1
                else:
                    i, state = end + 2, None
            elif state and state[0] == "\n":  # A PHP heredoc's text, up to a hole; a nowdoc's, to the line's end.
                stop = PHP_TEXT_STOP.search(line, i) if holes else None
                while stop and stop.group() == "\\":
                    stop = PHP_TEXT_STOP.search(line, stop.end() + 1)
                end = max(i + 1, stop.start()) if stop else len(line)
                code.append("s" * (end - i))
                i = end
            elif state:
                if line[i] == "\\" and not (language in NO_ESCAPES and state.startswith(NO_ESCAPES[language])):
                    code.append("s" * len(line[i:i + 2]))  # The string's, as its other characters are.
                    i += 2
                elif len(state) > 3 and line[i] == '"' and QUOTES.match(line, i).end() - i < len(state):
                    run = QUOTES.match(line, i).end() - i  # Fewer quotes than close C#'s raw string: its own.
                    code.append("s" * run)
                    i += run
                elif line.startswith(state, i):
                    code.append(state)
                    i, state, holes = i + len(state), None, None
                    while language == "Kotlin" and line.startswith('"', i) and code[-1] == '"""':
                        i += 1  # Kotlin's raw string ends at the last """ of a run of quotes: """a""""
                else:
                    code.append("s")
                    i += 1
            elif "/*" in markers and line.startswith("/*", i):
                state = "*/"
                i += 2
            elif any(line.startswith(m, i) for m in markers if m != "/*") and not (
                    attributes and line.startswith("#[", i)):
                in_php = php_code_after(line, i, in_php) if language == "PHP" else in_php
                break
            elif opens_raw and not glued.match(line[i - 1:i]) and opens_raw[0].match(line, i):
                opened = opens_raw[0].match(line, i)
                raw = opens_raw[1](opened)
                raw_escape = "\\" + raw.strip('"')
                holes = "{" if language == "C#" and "$" in opened.group() else None
                code.append('"')
                i = opened.end()
            elif language == "Swift" and line[i] == "#" and not glued.match(line[i - 1:i]):
                # A run of #s that opens no raw string at its first opens none at a # after it either, as they end
                # where it does: it's read once, not again from each.
                run = HASHES.match(line, i).end()
                code.append(line[i:run])
                i = run
            elif language == "PHP" and (line.startswith("?>", i) or PHP_OPEN.match(line, i)):
                opening = PHP_OPEN.match(line, i)  # PHP's code opens or closes, the tag's text kept as code.
                in_php = bool(opening)
                code.append(opening.group() if opening else "?>")
                i = opening.end() if opening else i + 2
            elif language == "PHP" and line.startswith("<<<", i):
                # A run of <, which PHP's code reads as <<s from its start: a heredoc or a nowdoc opens only at its
                # last three, in the code, so <<<<f opens none; the <s before them are copied at once.
                run = LESS_THANS.match(line, i).end() - i
                opened = php_heredoc(lines, n, i, starts) if in_php and run == 3 else None
                kept = len(line) - i if opened else run - 2 if run % 2 == 0 else max(2, run - 3)
                code.append('"' + "s" * (kept - 1) if opened else "<" * kept)
                i += kept
                if opened:  # Its text is on the lines after, its state its name after a newline, which no line holds.
                    state, holes = "\n" + opened[0], None if opened[1] else PHP_HOLES
            elif line.startswith('"""', i) or line.startswith("'''", i):
                state = QUOTES.match(line, i).group() if language == "C#" and line[i] == '"' else line[i:i + 3]
                holes = string_holes(language, quotes, state, line, i)
                code.append(state)
                i += len(state)
            elif line[i] == "/" and quotes == "regex" and regex_end(line, i, ends) and regex_may_start(code, out):
                end = regex_end(line, i, ends)  # A regular expression, which can hold quotes and brackets.
                code.append("/" + "s" * (end - i - 2) + "/")
                i = end
            elif line[i] == "'" and char_quote:
                literal = CHARACTER.match(line, i)  # A character, or else a Rust lifetime.
                code.append("s" if literal else " ")
                i += len(literal.group(0)) if literal else 1
            elif line[i] in "\"'`":
                state = line[i]
                holes = string_holes(language, quotes, state, line, i)
                code.append(state)
                i += 1
            elif templates and line[i] == templates[-1][2] and not templates[-1][0]:  # A hole's end: back in
                code.append("s")  # its string.
                _, _, _, state, holes, raw = templates.pop()
                i += 1
            elif templates and line[i] in templates[-1][1:3]:
                templates[-1][0] += 1 if line[i] == templates[-1][1] else -1
                code.append(line[i])
                i += 1
            else:
                code.append(line[i])
                i += 1
        if state in ('"', "'") and quotes != "spans" and not line.rstrip().endswith("\\") and not (
                language == "Rust" and state == '"'):
            state = holes = None  # Most languages end a one-quote string at the line's end; Rust's go on.
        # A line blank in the file is blank, in a string too, where its spaces, and the \r of a line a Windows
        # checkout ends with \r\n, would be s.
        out.append("".join(code) if line.strip() else "")
    if language in PREPROCESSED:
        out = preprocessed(lines, out, began_inside, *PREPROCESSED[language])
    return out, began_inside


# Ruby's literals: a heredoc's opening (<<~ID, <<-ID, <<ID, the ID maybe quoted), a % literal (%w[...],
# %r{...}, %(...)), a global variable whose name is punctuation ($", $'), and an operator's name, as after def
# or in a symbol (:<<, :/, :[]).
RUBY_HEREDOC = re.compile(r"<<([~-])?(?:([\"'`])([^\"'`\n]+)\2|([A-Za-z_]\w*))")
RUBY_PERCENT = re.compile(r"%([qQwWiIrsx]?)([^\w\s])")
RUBY_GLOBAL = re.compile(r"\$(?:[!@&`'+~=/\\,;.<>_*$?:\"]|-\w|\d+)")
RUBY_OPERATOR = r"\[\]=?|<=>|===?|=~|!=|!~|<<|>>|<=|>=|\*\*|[+\-~!]@?|[*/%<>^&|`]"
# Where an operator's name can follow def: after def and its spaces, or after a receiver and its . (def self.[]);
# and after undef, each of its names (undef `, +), or alias, both (alias ` run): a name, an operator's, or a symbol.
RUBY_DEF = re.compile(r"(?<![\w$@.:])def\s+")
RUBY_RECEIVER = re.compile(r"(?:self|@@?\w+|[A-Za-z_][\w:]*)\s*\.\s*")
RUBY_UNDEF = re.compile(r"(?<![\w$@.:])(undef|alias)\s+")
RUBY_OPERATOR_NAME = re.compile(RUBY_OPERATOR)
RUBY_NAME = re.compile(r":?(?:%s|[A-Za-z_\x80-\U0010ffff][0-9A-Za-z_\x80-\U0010ffff]*[?!=]?)" % RUBY_OPERATOR)
RUBY_NAMES_GO_ON = (re.compile(r"\s*,\s*"), re.compile(r"\s+"))  # Between undef's names, and alias's.
RUBY_SYMBOL_OPERATOR = re.compile(r":(?:%s)" % RUBY_OPERATOR)
# The words after which a value can start, so that a /, a % or a ? opens a literal; none is over 6 letters.
RUBY_VALUE_AFTER = re.compile(r"(?<![\w$@.:])(?:if|unless|elsif|while|until|and|or|not|when|in|return|then|do|"
                              r"else|case|yield|raise|next|break|puts|print|p|begin)$")
RUBY_CHARACTER = re.compile(r"\?(?:\\.|[^\s\w])(?!\w)")
RUBY_PAIRS = {"(": ")", "[": "]", "{": "}", "<": ">"}
RUBY_NAME_CHARACTER = re.compile(r"\w|[^\x00-\x7f]")
# Ruby's code that starts nothing: not a comment, an operator's name, a symbol, a quote, a global, a heredoc,
# a % literal, a regular expression, a character or a brace.
RUBY_PLAIN = re.compile(r"[^#\[\]<=>!~+\-*/%^&|`:\"'$?{}]+")


def ruby_def_names(line):
    """The columns of a line of Ruby where an operator's name can start, after def, undef or alias: worked out once
    per line, not again from the line's start for each operator."""
    names = set()
    for found in RUBY_DEF.finditer(line):
        receiver = RUBY_RECEIVER.match(line, found.end())
        names.update([found.end()] + ([receiver.end()] if receiver else []))
    for found in RUBY_UNDEF.finditer(line):
        alias = found.group(1) == "alias"
        at, between = found.end(), RUBY_NAMES_GO_ON[alias]
        for _ in range(2 if alias else len(line)):
            names.add(at)
            name = RUBY_NAME.match(line, at)
            gap = between.match(line, name.end()) if name else None
            if not gap:
                break
            at = gap.end()
    return names


def ruby_before(line, i):
    """What comes before line[i] in Ruby, past spaces: the column after it (0 if nothing does), and whether it ends
    with a word such as if or return (RUBY_VALUE_AFTER). Read in place, so a long line isn't copied, or searched
    from its start, for each character asked about."""
    end = i
    while end > 0 and line[end - 1].isspace():
        end -= 1
    return end, bool(end and RUBY_VALUE_AFTER.search(line, max(0, end - 6), end))


def ruby_value_may_start(line, i):
    """Whether a value can start at line[i] in Ruby, so that a /, % or ? there opens a literal rather than
    being an operator: at the start of the line, after an operator, an opening bracket, a comma or a word
    such as if or return; or after a method's name and a space, as in split /,/, when no space follows."""
    end, word = ruby_before(line, i)
    if not end:
        return True
    last = line[end - 1]
    ends_name = last in "?!" and bool(RUBY_NAME_CHARACTER.match(line[max(0, end - 2):end - 1]))  # empty?, save!
    if (last in "(,=!&|?:;{[+-*/%<>~^" and not ends_name) or word:
        return True
    after = line[i + 1:i + 2]
    return (last.isalnum() or last in "_?!") and i > 0 and line[i - 1].isspace() and \
        bool(after) and not after.isspace() and after != "="


def ruby_skeleton(lines):
    """skeleton() for Ruby, whose literals need more than quotes: regular expressions (/.../, %r{...}), %
    literals (%w[...], %q(...)), heredocs, whose text follows on the lines after the one that opens them,
    #{...} inside strings, characters such as ?", globals such as $", =begin ... =end comments and
    __END__. Each literal's text becomes s, and its delimiters "."""
    out, began_inside = [], []
    stack = []  # What's open: ["literal", closer, opener, nesting, interpolates] or ["code", braces] in #{...}.
    waiting, heredocs = [], deque()  # Heredocs opened on this line, and those whose text the next lines are.
    comment = ended = False
    for line in lines:
        if ended or comment:
            out.append("")
            began_inside.append(True)
            if comment and re.match(r"=end\b", line):
                comment = False
            continue
        if heredocs:
            out.append("s" * len(line.rstrip()) if line.strip() else "")
            began_inside.append(True)
            closer, indented = heredocs[0]
            if (line.strip() if indented else line.rstrip()) == closer:
                heredocs.popleft()
            continue
        if not stack and re.match(r"=begin\b", line):
            comment = True
            out.append("")
            began_inside.append(False)
            continue
        if not stack and line.rstrip() == "__END__":
            ended = True
            out.append("")
            began_inside.append(False)
            continue
        began_inside.append(bool(stack))
        code = []
        i, n = 0, len(line)
        names = None  # Where an operator's name can follow def on the line (ruby_def_names), when first asked.
        while i < n:
            c = line[i]
            top = stack[-1] if stack else None
            if top is not None and top[0] == "literal":
                _, closer, opener, nesting, interpolates = top
                if c == "\\":
                    code.append("s" * len(line[i:i + 2]))
                    i += 2
                elif interpolates and line.startswith("#{", i):
                    code.append("ss")
                    stack.append(["code", 0])
                    i += 2
                elif opener and c == opener:
                    top[3] += 1
                    code.append("s")
                    i += 1
                elif c == closer and nesting:
                    top[3] -= 1
                    code.append("s")
                    i += 1
                elif c == closer:
                    stack.pop()
                    code.append('"')
                    i += 1
                else:
                    code.append("s")
                    i += 1
                continue
            nested = top is not None  # In a #{...}: lexed as code, written as string.
            mark = (lambda text: "s" * len(text)) if nested else (lambda text: text)
            plain = RUBY_PLAIN.match(line, i)
            if plain:  # Code that starts nothing, at once.
                code.append(mark(plain.group()))
                i = plain.end()
                continue
            if c == "#":
                break  # A comment, to the end of the line.
            # What comes before c is read in place, never copied, so a long line stays quick.
            if c in "[]<=>!~+-*/%^&|`":
                names = ruby_def_names(line) if names is None else names
                name = RUBY_OPERATOR_NAME.match(line, i) if i in names else None
                if name:
                    code.append(mark(name.group(0)))
                    i = name.end()
                    continue
            symbol = RUBY_SYMBOL_OPERATOR.match(line, i) if c == ":" and line[i - 1:i] != ":" else None
            if symbol and not line.startswith("::", i):
                code.append(mark(symbol.group(0)))
                i = symbol.end()
                continue
            if c in "\"'`":
                stack.append(["literal", c, None, 0, c != "'"])
                code.append('"')
                i += 1
                continue
            if c == "$":
                variable = RUBY_GLOBAL.match(line, i)
                if variable:
                    code.append(mark("$v" + "v" * (len(variable.group(0)) - 2)))
                    i = variable.end()
                    continue
            if c == "<" and line.startswith("<<", i):
                heredoc = RUBY_HEREDOC.match(line, i)
                bare = heredoc and not heredoc.group(1) and not heredoc.group(2)
                if heredoc and not (bare and (not heredoc.group(4)[0].isupper() or not ruby_value_may_start(line, i))):
                    waiting.append((heredoc.group(3) or heredoc.group(4), bool(heredoc.group(1))))
                    code.append(mark('""'))
                    i = heredoc.end()
                    continue
            if c == "%" and ruby_value_may_start(line, i):
                literal = RUBY_PERCENT.match(line, i)
                if literal:
                    kind, delimiter = literal.groups()
                    stack.append(["literal", RUBY_PAIRS.get(delimiter, delimiter),
                                  delimiter if delimiter in RUBY_PAIRS else None, 0, kind in "QWIrx"])
                    code.append('"')
                    i = literal.end()
                    continue
            if c == "/" and ruby_value_may_start(line, i):
                stack.append(["literal", "/", None, 0, True])
                code.append('"')
                i += 1
                continue
            # A ? straight after a name's character ends the name, as in next? and nil?; else after a
            # bracket, an = or a word such as return, it can open a character, as ?a.
            if c == "?" and not RUBY_NAME_CHARACTER.match(line[i - 1:i]):
                end, word = ruby_before(line, i)
                character = RUBY_CHARACTER.match(line, i) if not end or line[end - 1] in "(,=[{" or word else None
                if character:
                    code.append(mark("s" * len(character.group(0))))
                    i = character.end()
                    continue
            if nested and c == "{":
                top[1] += 1
            elif nested and c == "}":
                if top[1] == 0:
                    stack.pop()
                    code.append("s")
                    i += 1
                    continue
                top[1] -= 1
            code.append(mark(c))
            i += 1
        if not began_inside[-1] and re.match(r"\s*<<[~-]?[\"'`A-Za-z_]", line) and waiting:
            began_inside[-1] = True  # A heredoc's opening that starts its line, at any indentation, goes on.
        heredocs.extend(waiting)
        waiting = []
        out.append("".join(code) if line.strip() else "")  # Blank, in a string too, as skeleton's are.
    return out, began_inside


def regex_end(line, i, ends):
    """Where the JavaScript regular expression that may open with the / at line[i] ends, past its closing /; or None
    if none opens there. ends keeps what's been read of the line, so that a line of thousands of / and [, or of \\/,
    isn't read again from each /: per [ found to open a class, where the expression it's in ends, and so for each [
    inside that class, as a class read from it reads on from where the outer one does; and per / read past as an
    escape's, \\/, where one that opens with it would end, as it reads on from where the expression it's in does."""
    if i in ends:
        return ends[i]
    j, opened, escaped = i + 1, [], []
    while True:
        run = j
        j = REGEX_RUN.match(line, j).end()
        k = line.find("/", run, j)
        while k >= 0:
            escaped.append((k, j))
            k = line.find("/", k + 1, j)
        if line[j:j + 1] != "[":  # Its closing /, unless it holds nothing; or else the line's end, or a \ ending it.
            end = j + 1 if line[j:j + 1] == "/" and j > i + 1 else None
            break
        if j in ends:
            end = ends[j]
            break
        found = REGEX_CLASS.match(line, j)
        stop = found.end() if found else len(line)
        k = j
        while 0 <= k < stop:
            opened.append(k)
            k = line.find("[", k + 1, stop)
        if not found:
            end = None
            break
        j = stop
    for k in opened:
        ends[k] = end
    for k, stop in escaped:  # One that opens just before its run's closing / holds nothing.
        ends[k] = None if stop == k + 1 and line[stop:stop + 1] == "/" else end
    ends[i] = end
    return end


def regex_may_start(code, out):
    """Whether a / in JavaScript, after the line's code so far (code, as pieces) or else the last line's,
    opens a regular expression rather than dividing: it comes after an operator, an opening bracket or an
    arrow, or after a word that only an expression can follow, such as return or typeof. Only the last
    few characters are read, so a long line stays quick."""
    # The pieces read back, their length and that of the spaces they end with: a word and the character before it
    # are 7 at most, so 9 characters past those spaces say all that's asked, however many pieces hold them.
    pieces, length, spaces = [], 0, None
    for piece in reversed(code):
        pieces.append(piece)
        if spaces is None and piece.strip():
            spaces = length + len(piece) - len(piece.rstrip())
        length += len(piece)
        if spaces is not None and length - spaces > 8:
            break
    before = "".join(reversed(pieces)).rstrip() or next((line.rstrip() for line in reversed(out) if line.strip()), "")
    return not before or before[-1] in "(,=:[!&|?{};" or before.endswith("=>") or bool(REGEX_AFTER.search(before))


def indent_of(line):
    """The width of a line's indentation, a tab counting four."""
    line = line.expandtabs(4)
    return len(line) - len(line.lstrip())


def indent_unit(lines, code, starts):
    """The file's step of indentation: the commonest increase after a line that opens a block
    (ending in : or {), or failing that after any code line."""
    after_block, after_any = Counter(), Counter()
    last, opens = 0, False
    for line, skeleton_line, start in zip(lines, code, starts):
        if not skeleton_line.strip() or start:
            continue
        step = indent_of(line) - last
        if 0 < step <= 8:
            (after_block if opens else after_any)[step] += 1
        last, opens = indent_of(line), skeleton_line.rstrip().endswith((":", "{"))
    steps = after_block or after_any
    return steps.most_common(1)[0][0] if steps else 4


def signature_end(balance, start):
    """The line where the definition at start closes the brackets it opens: its own, or the last of a
    signature split over lines. If they don't close within 50 lines, its own. balance is how many more
    brackets each line opens than it closes."""
    depth = 0
    for i in range(start, min(len(balance), start + 50)):
        depth += balance[i]
        if depth <= 0:
            return i
    return start


def indent_ends(code, inside, open_brackets, widths):
    """What body_by_indent needs, worked out once per file, so that finding a function's end by indentation
    takes about as long however many functions the file holds, nested or not: per line, the next line of
    code outside a string at or after it (or None); the first such line after it whose brackets left open
    and indentation, compared in that order, are less than its own (or None); and the last line of code
    before it, in or out of a string (or None)."""
    n = len(code)
    keys = [(open_brackets[i], widths[i]) if code[i].strip() and not inside[i] else None for i in range(n)]
    plain, upcoming = [None] * (n + 1), None
    for i in range(n - 1, -1, -1):
        upcoming = i if keys[i] is not None else upcoming
        plain[i] = upcoming
    shallower, waiting = [None] * n, []
    for i in range(n):
        if keys[i] is not None:
            while waiting and keys[waiting[-1]] > keys[i]:
                shallower[waiting.pop()] = i
            waiting.append(i)
    before, latest = [], None
    for i in range(n + 1):
        before.append(latest)
        if i < n and code[i].strip():
            latest = i
    balance = [sum(line.count(c) for c in OPEN) - sum(line.count(c) for c in CLOSE) for line in code]
    return keys, plain, shallower, before, balance


def body_by_indent(code, ends, start, with_end):
    """The last line of the function defined at start, by indentation. Its body starts after its
    signature, whose last line a formatter puts at the definition's own indentation, as in ) -> int:.
    A line inside a string, or inside brackets opened after the definition began, continues another, so
    its indentation says nothing; and the brackets the definition is in, as in Class.new { def ... },
    end it when they close. ends is indent_ends' answer for the file. The body ends before the first line of
    code outside a string, after the signature, whose brackets left open and indentation, in that order, are
    no more than the definition's own."""
    keys, plain, shallower, before, balance = ends
    own = keys[start]
    last = signature_end(balance, start)
    while True:
        stop = plain[last + 1]
        while stop is not None and keys[stop] > own:  # Each line between it and its next shallower is deeper.
            stop = shallower[stop]
        if stop is None:
            return max(last, before[len(code)])
        last = max(last, before[stop] if before[stop] is not None else last)
        # Its end is at its own indentation: one further out ends the class around a method that has none,
        # written on one line. So are a rescue, an else and an ensure of the whole method's.
        word = re.match(r"(end|rescue|ensure|else)\b", code[stop].strip()) if with_end else None
        if keys[stop][0] < own[0] or not word or keys[stop] != own:
            return last
        last = stop
        if word.group(1) == "end":
            return last


# How a signature goes on past the end of a line, as a return type or a constraint split over lines, at the
# end of that line or at the start of the next (past any preprocessor's lines); or the body's { on a line of
# its own, or a macro in capitals that annotates it (EXCLUSIVE_LOCKS_REQUIRED(mu), SPDLOG_NOEXCEPT), indented
# further than the definition: one at its indentation is a definition of its own, as a macro that makes one.
SIGNATURE_GOES_ON = re.compile(r"(?:[|&:.,<(\[{=]|->|=>|\b(?:where|extends|implements|requires))$")
SIGNATURE_NEXT = re.compile(r"\s*(?:[{:=,.?|&>)\]]|->|=>|(?:where|throws|rethrows|async|noexcept|requires|"
                            r"extends|implements|try)\b)")
SIGNATURE_MACRO = re.compile(r"\s*[A-Z][A-Z0-9_]{2,}\b")
# In C++ the next line can also start with a qualifier, as in const LOCKS_REQUIRED(mu) {; and in Java a throws
# at a line's end goes on with its exceptions on the next (Swift's throws ends a signature).
SIGNATURE_NEXT_CPP = re.compile(r"\s*(?:const|volatile|override|final)\b")
SIGNATURE_GOES_ON_JAVA = re.compile(r"\bthrows$")


def body_by_brackets(code, inside, start, column=0, language=None, opened=None):
    """The last line of a function's body, by matching brackets from code[start][column] on, where its
    definition starts or, if it's known, its body; None if no body follows, as for a declaration, or if
    its brackets never close. A block ends where its brace closes; an expression, such as an arrow
    function's, at the end of a line outside brackets that it doesn't go on from (goes_on). In C++, a
    constructor's initializers after its : run to its body's {, whatever lines they hold (a directive, a
    macro), and can be braces, as in : size_{n} {, which open right after a name or a >, unlike its body's.
    The line where a block opens is added to opened, if given."""
    cpp = language == "C++"
    depth = carried = 0
    initializers = False  # Past a constructor's : in C++, so a { after a name is an initializer's.
    expression = False
    arrow = False  # An arrow ended the last line, so this one says which kind of body it is.
    signed = False  # A parameter list has closed, so a body or the rest of the signature comes next.
    flat = 0  # Lines read outside brackets.
    brackets = brackets_of(code)
    closes = brackets["closes"]
    for i in range(start, len(code)):
        offset = column if i == start else 0
        line = code[i][offset:]
        closed = line.find(")")  # Where a parameter list may have closed first, for an = after it.
        if arrow and line.strip():
            expression, arrow = not line.strip().startswith("{"), False
        scan = line
        if expression:  # An expression from this line's start: only its brackets matter.
            depth += brackets["net"][i]
            scan = ""
        for j, c in enumerate(scan):
            if not expression and depth == 0:
                if c == "{" and not (initializers and re.match(r"[\w>]", line[j - 1:j])):  # A block: it ends
                    end = closes.get((i, j + offset))  # where its brace closes.
                    if end and opened is not None:
                        opened.append(i)
                    return end[0] if end else None
                elif c == ":" and cpp and signed and ":" not in (line[j - 1:j], line[j + 1:j + 2]):
                    initializers = True
                elif line.startswith("=>", j):
                    rest = line[j + 2:].strip()
                    expression, arrow = bool(rest) and not rest.startswith("{"), not rest
                elif c == "=" and 0 <= closed < j and line[j - 1:j] not in "=!<>" and \
                        (line[j + 1:j + 2] or " ") not in "=>":
                    expression = True  # Kotlin's fun f() = ..., C++'s = default.
                elif c == ";":
                    return None
            if c in OPEN:
                depth += 1
            elif c in CLOSE:
                depth -= 1
                if depth < 0 and not expression:  # The block around it closed first: a declaration, as a protocol's.
                    return None
                signed = signed or (depth == 0 and c == ")")
        if signed and not expression and not arrow and not initializers and depth == 0 and not column and \
                line.strip() and not line.lstrip().startswith("#") and \
                not SIGNATURE_GOES_ON.search(line.rstrip()[-12:]) and \
                not (language == "Java" and SIGNATURE_GOES_ON_JAVA.search(line.rstrip()[-12:])):
            # A body's { follows its signature on the same line or the next, unless the next goes on with it
            # (where, throws, ->, :...); else it's a declaration with none, as an interface's method.
            following = next((n for n in code[i + 1:i + 20] if n.strip() and not n.lstrip().startswith("#")), "")
            deeper = len(following) - len(following.lstrip()) > len(code[start]) - len(code[start].lstrip())
            if not SIGNATURE_NEXT.match(following) and not (deeper and SIGNATURE_MACRO.match(following)) and \
                    not (cpp and SIGNATURE_NEXT_CPP.match(following)):
                return None
        if expression and depth <= 0 and line.strip():
            if not goes_on(code, inside, i):
                return i
            # Fifty lines in a row that only go on by their operators, outside brackets, aren't one
            # expression: stop, so a file of such lines isn't read again for each of them.
            carried += 1
            if carried > 50:
                return i
        elif depth > 0:
            carried = 0
        flat += depth <= 0
        if not expression and (flat > 30 or i - start > SIGNATURE_LINES):  # Not a definition, or not one with
            return None  # a body: stop after 30 lines outside brackets, or a parameter list longer than any.
    return None


def goes_on(code, inside, i):
    """Whether an expression goes on after line i, which ends outside any brackets: the line ends with an
    operator, as in Kotlin's fun f() = and an arrow function that returns another; or inside a string, such
    as a template literal; or the next line starts with an operator, as a ternary or a chain of calls split
    over lines does."""
    if GOES_ON.search(code[i].rstrip()[-3:]) or (i + 1 < len(inside) and inside[i + 1]):
        return True
    following = next((line for line in code[i + 1:i + 20] if line.strip()), "")
    return bool(GOES_ON_NEXT.match(following))


def docstrings(code, inside, continued):
    """The lines of Python's statements that are only a string, as a docstring is: one that starts a
    line outside any brackets, and has nothing after its closing quote."""
    found = []
    for i, line in enumerate(code):
        match = None if inside[i] or continued[i] else DOCSTRING.match(line)
        if not match or (i and code[i - 1].rstrip().endswith("\\")):
            continue
        # The string's insides are s by now, so the first quote of its kind left closes it.
        quote, end, rest = match.group(1), i, line[match.end():]
        while quote not in rest and end + 1 < len(code) and inside[end + 1]:
            end += 1
            rest = code[end]
        if quote in rest and not rest.split(quote, 1)[1].strip():
            found.extend(range(i, end + 1))
    return found


# Rust's item, after its visibility (pub, pub(crate)) and qualifiers (const fn, unsafe impl, extern "C" fn): the
# keyword that says which, union only before a union's name and what follows that, as it can name a variable; a
# module's head, before its body's bracket; an attribute's opening, outer (#[...]) or inner (#![...]); a cfg
# attribute's; what stops the reading of an item's head; and a ; after its body (struct S { ... };).
RUST_ITEM = re.compile(r"(?:pub(?:\s*\([^()]*\))?\s+)?(?:(?:const|async|unsafe|safe|default|extern\s*\"s*\")\s+)*"
                       r"(fn|impl|mod|trait|struct|enum|union(?=\s+(?:r#)?\w+\s*(?:[<{]|where\b|$))|type|use|static|"
                       r"const|extern|macro_rules(?=\s*!))\b")
RUST_MODULE_HEAD = re.compile(r"(?<![\w#])(?:pub(?:\s*\([^()]*\))?\s+)?mod\s+(?:r#)?\w+\s*$")
RUST_OUTER = re.compile(r"#\s*\[")
RUST_INNER = re.compile(r"#\s*!\s*\[")
RUST_CFG, cfg_needs_test = scoping.RUST_CFG, scoping.cfg_needs_test  # Shared with the heatmap's test modules.
ITEM_STOPS = re.compile(r"[(){}\[\];<>#]")
SEMICOLON_AFTER = re.compile(r"\s*;")
# What comes before a macro's brackets: an invocation's name and its ! (quote! {...}, vec![...]), or a macro_rules!
# definition's name; and how far back on a bracket's line that, or a module's head before its body's brace, is read.
RUST_MACRO_BEFORE = re.compile(r"(?:\w!|macro_rules\s*!\s*(?:r#)?\w+)\s*$")
BEFORE_BRACKET = 200


def before_space(code, i, j):
    """The line and column of the last character before code[i][j] that isn't a space, or None; read back from
    there, past spaces only."""
    while i >= 0:
        line, k = code[i], min(j, len(code[i])) - 1
        while k >= 0 and line[k].isspace():
            k -= 1
        if k >= 0:
            return i, k
        i -= 1
        j = len(code[i]) if i >= 0 else 0
    return None


def joined(code, start, end):
    """The skeleton's text from code[start] to code[end], both included, its lines joined by spaces."""
    (i, j), (k, m) = start, end
    return code[i][j:m + 1] if i == k else " ".join([code[i][j:]] + code[i + 1:k] + [code[k][:m + 1]])


def parameter_attributes(code, k, at):
    """Where a run of attributes from code[k][at] on ends, if it's a generic parameter's, in an item's own
    generics: after a < or a , and before a parameter, not an item (impl<#[a] T>, fn f<T, #[cfg(x)] U>); or None."""
    before = before_space(code, k, at)
    if not before or code[before[0]][before[1]] not in "<,":
        return None
    closes, after = brackets_of(code)["closes"], (k, at)
    while after and RUST_OUTER.match(code[after[0]], after[1]):
        end = closes.get((after[0], code[after[0]].index("[", after[1])))
        after = js_next(code, end[0], end[1], limit=50) if end else None
    item = RUST_ITEM.match(code[after[0]], after[1]) if after else None
    return after if after and (not item or item.group(1) == "const") else None


def rust_item_end(code, i, j, body=True):
    """Where the Rust item whose head goes on from code[i][j] ends, as its line, column and character. With a body
    (body), the bracket that closes it, the first { outside other brackets and outside a type's arguments, as a
    const generic's (Grid<{ 2 * 3 }>), or the ; just after it (struct S { ... };); or else the ; that ends it, as a
    declaration's. Without, as a constant, a static, a type alias or a use has none, the ; that ends it, its value's
    or its group's braces passed whole (if cfg!(unix) { 1 } else { 2 }, a::{b, c}), however many lines its value
    holds. None if no end comes, as when the brackets around it close first, or the next item's attribute
    comes, not a parameter's in its own generics (parameter_attributes), or for an item with a body none comes
    within SIGNATURE_LINES lines."""
    closes = brackets_of(code)["closes"]
    k, col, angles = i, j, 0
    while k < len(code) and (not body or k - i <= SIGNATURE_LINES):
        stop = ITEM_STOPS.search(code[k], col)
        if stop is None:
            k, col = k + 1, 0
            continue
        c, at = stop.group(), stop.start()
        if c == ";":
            return k, at, c
        if c == "#":  # Another item's attribute: this one has no end. A raw name's # (r#match) goes on.
            if RUST_INNER.match(code[k], at):
                return None
            if RUST_OUTER.match(code[k], at):  # Unless it's a parameter's in this item's own generics.
                past = parameter_attributes(code, k, at) if angles > 0 else None
                if past is None:
                    return None
                k, col = past
                continue
            col = at + 1
            continue
        if c in "<>":  # A type's arguments, but not an arrow's >.
            angles += 1 if c == "<" else 0 if at and code[k][at - 1] in "-=" else -1
            col = at + 1
            continue
        end = closes.get((k, at)) if c in OPEN else None
        if end is None:
            return None
        if c == "{" and body and angles <= 0:
            semicolon = SEMICOLON_AFTER.match(code[end[0]], end[1])  # Read there: the rest of the line isn't copied.
            return end[0], semicolon.end() - 1 if semicolon else end[1] - 1, "}"
        k, col = end  # Brackets before the body, as parameters' or an array's type, [u8; 3], are passed whole.
    return None


def rust_open_brackets(code, i, col, memo):
    """The brackets open at code[i][col], as brackets_of's stacks link them, the innermost first. memo keeps those
    open where the last call stopped on its line, so the calls on one long line, in their order, read it once."""
    scan = memo.get("scan")
    stack, start = (scan[2], scan[1]) if scan and scan[0] == i and scan[1] <= col else \
        (brackets_of(code)["stacks"][i], 0)
    for found in BRACKET.finditer(code[i], start, col):
        if found.group() in OPEN:
            stack = ((i, found.start(), found.group()), stack)
        elif stack is not None:
            stack = stack[1]
    memo["scan"] = (i, col, stack)
    return stack


def rust_in_macro(code, i, col, memo):
    """Whether code[i][col] is in a macro's brackets, an invocation's or a macro_rules! definition's, whose text is
    the macro's, not code of its own. memo keeps the answer per bracket, so however deep a file's brackets nest,
    each is looked at once; and for rust_open_brackets, where the last call stopped on its line."""
    stack = rust_open_brackets(code, i, col, memo)
    path = []
    while stack is not None and stack[0][:2] not in memo:
        path.append(stack[0])
        stack = stack[1]
    inside = memo[stack[0][:2]] if stack is not None else False
    for line, at, _ in reversed(path):
        inside = inside or bool(RUST_MACRO_BEFORE.search(code[line], max(0, at - BEFORE_BRACKET), at))
        memo[(line, at)] = inside
    return inside


def rust_test_items(code):
    """Rust's items compiled only for tests, in the skeleton's lines (code), as (first, last) indexes of lines, the
    outermost only: an item, whatever it is (a module, a function, an impl, a struct, a use...), whose cfg needs
    test (cfg_needs_test), from the line of its first attribute to the bracket that closes its body or the ; that
    ends it, but for a line it shares with other code. The cfg is among the attributes before it, or for a module
    first in its body (#![cfg(test)]). A module declared with mod tests; is a file of its own and sets nothing
    aside here; a cfg on what isn't an item, as a statement in a function's body, a struct's field or a generic
    parameter (fn f<#[cfg(test)] const N: usize>), is that code's, and so is one in a macro's text (rust_in_macro)."""
    closes = brackets_of(code)["closes"]
    opening = None  # Where each closing bracket's opening one is, worked out when first needed.
    found, macros = set(), {}
    edges = {}  # Per line, the columns of its first and last characters that aren't spaces, worked out once.

    def edge(k):
        if k not in edges:
            text = code[k]
            edges[k] = (len(text) - len(text.lstrip()), len(text.rstrip()) - 1)
        return edges[k]
    # Where the last walk over a run of attributes stopped, and the brackets an inner cfg was read in, a module's
    # body's or not: each run, and each module, is read once, however many cfgs it holds.
    walked, modules = (-1, -1), set()
    for i, line in enumerate(code):
        for cfg in RUST_CFG.finditer(line) if "cfg" in line else ():
            if (i, cfg.start()) < walked:
                continue
            end = closes.get((i, line.index("[", cfg.start())))
            if end is None or not cfg_needs_test(joined(code, (i, cfg.start()), (end[0], end[1] - 1))) or \
                    rust_in_macro(code, i, cfg.start(), macros):
                continue
            if RUST_INNER.match(line, cfg.start()):  # The module's whose body it's first in.
                stack = rust_open_brackets(code, i, cfg.start(), macros)  # As rust_in_macro just read them.
                if stack is None or stack[0][:2] in modules:
                    continue
                k, c, bracket = stack[0]
                modules.add((k, c))
                head = RUST_MODULE_HEAD.search(code[k], max(0, c - BEFORE_BRACKET), c) if bracket == "{" else None
                body = closes.get((k, c)) if head else None
                if body is None:
                    continue
                start, end = (k, head.start()), (body[0], body[1] - 1)
            else:  # The item after it, past any other attributes.
                at, walked = js_next(code, end[0], end[1], limit=50), end
                while at and RUST_OUTER.match(code[at[0]], at[1]):
                    after = closes.get((at[0], code[at[0]].index("[", at[1])))
                    at = js_next(code, after[0], after[1], limit=50) if after else None
                    walked = after or walked
                item = RUST_ITEM.match(code[at[0]], at[1]) if at else None
                ends = rust_item_end(code, at[0], item.end(), item.group(1) not in ("const", "static", "type", "use")) \
                    if item else None
                if ends is None or (ends[2] == ";" and item.group(1) == "mod"):
                    continue
                start, end = (i, cfg.start()), ends[:2]
            at = before_space(code, *start)
            while at and code[at[0]][at[1]] == "]":  # The attributes before it, the nearest first.
                if opening is None:
                    opening = dict(((k, c - 1), begin) for begin, (k, c) in closes.items())
                begin = before_space(code, *opening[at]) if at in opening else None
                if not begin or code[begin[0]][begin[1]] != "#":  # Not one, or an inner one: the enclosing code's.
                    break
                start, at = begin, before_space(code, *begin)
            if at and code[at[0]][at[1]] in "<,":  # No item follows a < or a ,: a generic parameter does.
                continue
            # Its lines, but for one it shares with other code, before its first attribute or after its end, which
            # stays counted with that code's functions.
            first = start[0] + (edge(start[0])[0] < start[1])
            last = end[0] - (edge(end[0])[1] > end[1])
            if first <= last:
                found.add((first, last))
    outermost = []
    for first, last in sorted(found):
        if not outermost or first > outermost[-1][1]:
            outermost.append((first, last))
    return outermost


TYPE_ARGUMENTS_IN = re.compile(r"(?<=\w)" + ANGLED)


def by_pattern(pattern, listed=False):
    """A language's way of finding its definitions from a regular expression: the name is whichever
    group matched, and the body is looked for from the start of the line. With listed, as in the C family,
    a line after one that ends with a , or with a : after a ) goes on with a list, as a constructor's
    initializers do (: cache_(...),  db_(nullptr),), so it holds no definition; one after public: may."""
    pattern = re.compile(pattern)

    def find(code, i):
        # Each of the C family's shapes holds a (, so a line with none isn't read for one: a line of thousands of > or
        # [...] can be split between a template, annotations and types in more ways than one, each tried.
        match = pattern.match(code[i]) if not listed or "(" in code[i] else None
        name = next((g for g in match.groups() if g), None) if match else None
        if not name:
            return None
        if listed:
            previous = next((code[k].rstrip() for k in range(i - 1, max(-1, i - 4), -1) if code[k].strip()), "")
            before_colon = previous[:-1].rstrip() if previous.endswith(":") else None
            if previous.endswith(",") or before_colon == "" or (before_colon or "").endswith(")"):
                return None
        before = code[i][:next(match.start(n) for n in range(1, len(match.groups()) + 1) if match.group(n))]
        if before.count("[") > before.count("]"):  # Inside an attribute, as C#'s [assembly: Foo()].
            return None
        if re.match(r"\w", name) and not name.startswith("operator"):
            name = TYPE_ARGUMENTS_IN.sub("", name)  # Get<T> is Get, SkipList<Key, Cmp>::Insert SkipList::Insert.
        return name, (i, 0)
    return find


def c_function(pattern, language):
    """C's and C++'s way of finding definitions: by their shapes, and also a name alone at the margin whose
    parameters open the next line, as dtoa.c writes them (jvp_strtod, then (struct ...) below); in C++ also a
    qualified one at any indentation (Version::Version, then (unsigned major, ...) below)."""
    find = by_pattern(pattern, listed=True)
    alone = re.compile(r"^" + not_a_name(language) + r"((?!\d)\w+)\s*$" +
                       (r"|^\s*((?!\d)\w+(?:::~?\w+)+)\s*$" if language == "C++" else ""))

    def find_c(code, i):
        found = find(code, i)
        name = alone.match(code[i]) if not found else None
        if name:
            following = next((k for k in range(i + 1, min(len(code), i + 3)) if code[k].strip()), None)
            if following is not None and code[following].lstrip().startswith("("):
                return next(g for g in name.groups() if g), (i, 0)
        return found
    return find_c


FIND = dict((lang[0], lang[2] if callable(lang[2]) else by_pattern(lang[2])) for lang in LANGUAGES)
FIND["C"], FIND["C++"] = c_function(c_shapes("C"), "C"), c_function(CPP_SHAPES, "C++")
FIND["Java"], FIND["C#"] = [by_pattern(dict((lang[0], lang[2]) for lang in LANGUAGES)[name], listed=True)
                            for name in ("Java", "C#")]


def functions(path, text, set_aside=None):
    """The file's code lines, its functions as (name, first line, last line, code lines, deepest), and its language.
    With set_aside, a list, the code compiled only for tests (Rust's #[cfg(test)] items) is left out,
    as test files are: its lines are in neither the file's nor a function's, and no function in it is found.
    Each part left out is added to set_aside, as (first line, last line, code lines, functions)."""
    language = BY_EXTENSION.get(os.path.splitext(path)[1].lower())
    if text.startswith("\ufeff"):  # A byte-order mark, as Visual Studio starts a file with: not code.
        text = text[1:]
    lines = text.split("\n")
    comments = language[4] if language else "# //"
    if language and language[0] == "Ruby":
        code, inside = ruby_skeleton(lines)
    else:
        code, inside = skeleton(lines, comments, language[5] if language else "", language and language[0] == "PHP",
                                language and language[0])
        if language and language[0] == "C" and path.lower().endswith((".h", ".inl")) and \
                cpp_header(code):
            language = BY_EXTENSION[".hpp"]
            code, inside = skeleton(lines, comments, language[5], False, language[0])
    counted = [bool(c.strip()) for c in code]
    if not language:
        return sum(counted), None, None
    name, _, _, ending, _, _ = language
    find = FIND[name]
    # A line that starts inside open brackets continues the one before, so it says nothing about
    # nesting. Braces are brackets too where indentation makes the blocks.
    opening = "([{" if ending != "brackets" else "(["
    closing = "".join(CLOSE[OPEN.index(c)] for c in opening)
    continued, open_brackets, depth = [], [], 0
    for line in code:
        continued.append(depth > 0)
        open_brackets.append(depth)
        depth = max(0, depth + sum(line.count(c) for c in opening) - sum(line.count(c) for c in closing))
    if name == "Python":  # Docstrings are documentation, as comments are.
        for i in docstrings(code, inside, continued):
            counted[i] = False
    parts = [(first, last, sum(counted[first:last + 1])) for first, last in rust_test_items(code)] \
        if set_aside is not None and name == "Rust" else []
    for first, last, _ in parts:
        counted[first:last + 1] = [False] * (last + 1 - first)
    skip = [a or b for a, b in zip(inside, continued)]
    unit = indent_unit(lines, code, skip)
    widths = [indent_of(line) for line in lines]
    ends = indent_ends(code, inside, open_brackets, widths) if ending != "brackets" else None
    # The indentation of each line a function's nesting is read from, and how many code lines come before each
    # line, so a function's deepest nesting and its code lines are read off at once, however long it is.
    deepest_in = range_max([w if c and not s else -1 for w, c, s in zip(widths, counted, skip)])
    before = [0]
    for c in counted:
        before.append(before[-1] + c)
    found = []
    signature_until = -1  # In C++, no definition starts in another's signature, as among its initializers,
    for start in range(len(code)):  # nor on the line its body opens; and in C and C++, none in open brackets.
        defined = find(code, start) if not inside[start] and start > signature_until and not (
            continued[start] and name in ("C", "C++")) else None
        if not defined:
            continue
        if defined[0].startswith("`"):  # A name in backquotes, whose text the skeleton has as a string's.
            written = re.search(r"\bfunc?\s+[^`]*(`[^`]+`)", lines[start])
            defined = (written.group(1) if written else defined[0]), defined[1]
        if ending == "brackets":
            opened = []
            last = body_by_brackets(code, inside, *defined[1], language=name, opened=opened)
            if last is None:
                continue
            if name == "C++" and opened:
                signature_until = max(signature_until, opened[0])
        else:
            last = body_by_indent(code, ends, start, ending == "end")
        deepest = deepest_in(start + 1, last + 1)
        found.append((defined[0], start + 1, last + 1, before[last + 1] - before[start],
                      max(0, (deepest - widths[start]) // unit - 1) if deepest >= 0 else 0))
    if parts:  # Each function that starts in a part is that part's, found in one pass however many parts there are.
        part_of = [None] * len(code)
        for n, (first, last, _) in enumerate(parts):
            part_of[first:last + 1] = [n] * (last + 1 - first)
        counts = [0] * len(parts)
        for f in found:
            if part_of[f[1] - 1] is not None:
                counts[part_of[f[1] - 1]] += 1
        found = [f for f in found if part_of[f[1] - 1] is None]
        set_aside.extend((first + 1, last + 1, lines, count) for (first, last, lines), count in zip(parts, counts))
    return sum(counted), found, name


def range_max(values):
    """A function that gives the largest of values[i:j], or -1 if there are none, at once, from the largest
    of each run of 1, 2, 4, 8... values from each place, worked out first."""
    runs, width = [values], 1
    while width * 2 <= len(values):
        runs.append(list(map(max, runs[-1], runs[-1][width:])))
        width *= 2

    def largest(i, j):
        if j <= i:
            return -1
        level = (j - i).bit_length() - 1
        return max(runs[level][i], runs[level][j - (1 << level)])
    return largest


def band(length, cuts, kind):
    """The band a thing of this length is in, or None. Against the percentiles (cuts), the highest of the
    70th, 80th and 90th it reaches past kind's floor; the thing a percentile falls in reaches it, since
    some of its lines are past it. With no cuts, as when the percentiles lean on one thing, the highest of
    the reference points it's over, written >45 or >75 for a function."""
    closer, strong = REFERENCE[kind]
    if length <= closer:
        return None
    if cuts is None:
        return ">%d" % (strong if length > strong else closer)
    reached = [percent for percent, cut in zip(PERCENTS, cuts) if cut and length >= cut]
    return "%dth" % reached[-1] if reached else None


def leaning(things, kind):
    """The thing the percentiles lean on, if any, as (its name, its share of the lines in percent): one past
    kind's floor that holds a tenth of the lines and is half as long again as any other, so that it's its
    own 90th and every cut falls in it. A few things of one length lean on none of them."""
    ranked = sorted(things, reverse=True)
    total = sum(n for n, _ in things)
    if len(ranked) > 1 and ranked[0][0] > REFERENCE[kind][0] and ranked[0][0] * 10 >= total \
            and ranked[0][0] * 2 >= ranked[1][0] * 3:
        return ranked[0][1], 100 * ranked[0][0] // total
    return None


def weighted(lengths, percents=PERCENTS):
    """The lengths that each percent of all the lines are in things no longer than (Alves et al.)."""
    lengths = sorted(lengths)
    total = sum(lengths)
    out = []
    for percent in percents:
        running = 0
        for n in lengths:
            running += n
            if running >= total * percent / 100.0:
                out.append(n)
                break
        else:
            out.append(0)
    return out


def not_there(repo, missing):
    """Why files git tracks aren't in the working tree, for the output: those a sparse checkout leaves out (git
    marks them skip-worktree), and those deleted and not committed; a few of each by name."""
    sparse = left_out(repo)
    left_out_here = [p for p in missing if p in sparse]
    deleted = [p for p in missing if p not in sparse]
    parts = []
    if left_out_here:
        parts.append("%d file%s a sparse checkout leaves out (%s)" % (
            len(left_out_here), "" if len(left_out_here) == 1 else "s", a_few(left_out_here)))
    if deleted:
        parts.append("%d deleted and not committed (%s)" % (len(deleted), a_few(deleted)))
    return ", and ".join(parts)


def left_out(repo):
    """The files git tracks that a sparse checkout leaves out of the working tree, which git marks skip-worktree."""
    return set(entry[2:] for entry in (scoping.run(repo, "ls-files", "-t", "-z") or "").split("\0")
               if entry.startswith("S "))


def rust_texts(repo, paths):
    """The texts Rust's test modules are read in: the working tree's, and the index's of a file a sparse checkout
    leaves out of it, as rustc would read it there."""
    texts = working_texts(repo, paths)
    missing = [p for p in paths if p not in texts]
    sparse = left_out(repo) if missing else ()
    texts.update(scoping.texts_at(repo, "", [p for p in missing if p in sparse]))
    return texts


def working_texts(repo, paths):
    """The texts of the files the working tree holds, of those asked for; one missing, unreadable or binary is
    left out."""
    texts = {}
    for path in paths:
        try:
            with open(os.path.join(repo, path), "rb") as f:
                data = f.read()
        except OSError:
            continue
        if b"\0" not in data[:8000]:
            texts[path] = data.decode("utf-8", errors="replace")
    return texts


def a_few(paths):
    """The first five paths, and how many more."""
    names = paths[:5] + (["%d more" % (len(paths) - 5)] if len(paths) > 5 else [])
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def differs_said(repo, rust):
    """Where Rust was read here, the line saying the working tree differs from HEAD, the heatmap's, in it, if so."""
    differs = scoping.rust_read_differs(repo) if rust else 0
    if differs:
        print("Rust's test modules are read here from the working tree, which differs from HEAD in %d .rs, "
              "Cargo.toml or symlink file%s; the heatmap reads HEAD, so the two may set aside different files."
              % (differs, "" if differs == 1 else "s"))


def doubts_said(doubts):
    """The line naming the files set aside as tests that may not be (scoping.doubtful_tests), five at most."""
    return "Set aside as tests, but maybe not: %s%s. If one isn't a test, --not-test GLOB measures it." % (
        "; ".join("%s (%s)" % d for d in doubts[:5]), "; and %d more" % (len(doubts) - 5) if len(doubts) > 5 else "")


# --show's commits: how many of the repo's latest commits changed each function's lines, followed back from HEAD
# through each commit as git log -L FIRST,LAST:FILE follows them, by the diff it takes whatever the config says:
# Myers', with no indent heuristic and no context.
LOOKBACK = 1000
# How long reading the lookback may take, in seconds, before it stops at the commits read so far; and how long the
# file's changes in it may take, past which there are no counts.
LOOKBACK_SECONDS = 15
CHANGES_SECONDS = 30
# git log as lookback() reads it, whatever the config says: each commit's hash, parents, committer's time and
# author, each after a NUL; then, but for a merge, each file it changed, its status and path after a NUL, a
# rename's old path and new, found as the heatmap finds them; the root commit's files too; no signature, notes or
# colour, and names in UTF-8.
LOOKBACK_LOG = ["-c", "core.bigFileThreshold=512m", "log", "-z", "--root", "-M", "-l1000", "--name-status",
                "--no-show-signature", "--no-notes", "--no-color", "--encoding=UTF-8",
                "--format=%x00%H%x00%P%x00%ct%x00%aN <%aE>", "HEAD"]
# git diff-tree as changes() reads it: for each pair it's given, a commit and the parent it's diffed against, the
# commit's hash after a NUL, even where nothing changed; then the change to the files named, with no context, by
# git log -L's diff, read as text, renames found among the names; paths quoted as git does by default, with a/ and
# b/; nothing converted, run or coloured.
CHANGES = ["--literal-pathspecs", "-c", "core.bigFileThreshold=512m", "-c", "core.quotePath=true", "diff-tree",
           "--stdin", "--always", "--root", "-r", "-p", "-U0", "--inter-hunk-context=0", "--text", "-M", "-l1000",
           "--diff-algorithm=myers", "--no-indent-heuristic", "--no-ext-diff", "--no-textconv", "--no-color",
           "--src-prefix=a/", "--dst-prefix=b/", "--format=%x00%H"]
# git diff-index as working_change() reads it: HEAD's file against the working tree's, read as CHANGES reads a
# change, but that a carriage return at a line's end, which a checkout can add, isn't one.
WORKING = ["--literal-pathspecs", "-c", "core.bigFileThreshold=512m", "-c", "core.quotePath=true", "diff-index",
           "-p", "-U0", "--inter-hunk-context=0", "--text", "--ignore-cr-at-eol", "--diff-algorithm=myers",
           "--no-indent-heuristic", "--no-ext-diff", "--no-textconv", "--no-color", "--src-prefix=a/",
           "--dst-prefix=b/", "HEAD", "--"]
COMMIT_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z")  # A full hash, of SHA-1 or SHA-256.
STATUS = re.compile(r"[ACDMRTUXB][0-9]*\Z")  # A file's status in a commit, as --name-status gives it.
HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
ESCAPES = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}


class NoHistory(Exception):
    """Why a file's functions get no commits, said in the output in place of them."""


class Change(object):
    """A commit's change to a file, from its hunks as git writes them with no context, (first line before, lines
    before, first line after, lines after): where each hunk lies in the file after it, in half lines, so that line
    x is 2x and lines removed after line x are at 2x + 1; and how many lines the hunks up to each one remove, less
    those they add, so where a line after them was before."""

    def __init__(self, hunks):
        self.hunks, self.starts, self.ends, self.shifts = hunks, [], [], [0]
        for _, removed, at, added in hunks:
            self.starts.append(2 * at if added else 2 * at + 1)
            self.ends.append(2 * (at + added - 1) if added else 2 * at + 1)
            self.shifts.append(self.shifts[-1] + removed - added)

    def touches(self, first, last):
        """Whether it changed a line of first..last, or removed lines between two of them, as git log -L reads a
        change to lines."""
        k = bisect.bisect_left(self.ends, 2 * first)
        return k < len(self.ends) and self.starts[k] <= 2 * last

    def before(self, line, last):
        """Where line was before the change. In a hunk, its first line before, or with last, its last, so lines
        followed back take in the whole of a hunk that changed them; in lines it added, the line after them, or
        with last, the line before."""
        k = bisect.bisect_left(self.ends, 2 * line)
        if k < len(self.ends) and self.starts[k] <= 2 * line:
            before, removed = self.hunks[k][:2]
            return (before + removed - 1 if removed else before) if last else (before if removed else before + 1)
        return line + self.shifts[k]


def spans_joined(spans):
    """Spans of lines, (first, last), sorted, those that overlap or meet joined into one, as git log -L joins them."""
    out = []
    for first, last in sorted(spans):
        if out and first <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], last))
        else:
            out.append((first, last))
    return tuple(out)


def through(change, spans):
    """Spans of lines after a change, followed to before it: whether the change touched any of them, and where
    they were, none where it added them all."""
    touched, out = False, []
    for first, last in spans:
        touched = touched or change.touches(first, last)
        first, last = change.before(first, False), change.before(last, True)
        if first <= last:
            out.append((first, last))
    return touched, spans_joined(out)


def unquoted(name):
    """A path as git's diff writes it: in double quotes, C-style, where it holds a quote, a backslash, a control
    character or anything past ASCII, and with a tab after it where it holds a space."""
    if name.endswith(b"\t"):
        name = name[:-1]
    if len(name) < 2 or not name.startswith(b'"') or not name.endswith(b'"'):
        return name.decode("utf-8", "replace")
    out, body, i = bytearray(), name[1:-1], 0
    while i < len(body):
        if body[i:i + 1] == b"\\" and re.match(br"[0-7]{3}", body[i + 1:i + 4]):
            out.append(int(body[i + 1:i + 4], 8) & 0xff)
            i += 4
        elif body[i:i + 1] == b"\\" and body[i + 1:i + 2].decode("latin-1") in ESCAPES:
            out.append(ESCAPES[body[i + 1:i + 2].decode("latin-1")])
            i += 2
        else:
            out += body[i:i + 1]
            i += 1
    return out.decode("utf-8", "replace")


def read_patch(lines, i):
    """The changes in git's patch from lines[i] to the next commit's hash (a line that starts with a NUL) or the
    end: ({path after: (path before, or None where the change adds the file, Change)}, where it stopped). A
    hunk's lines are passed over by their count, so no text in them is read as more of the patch."""
    found, section = {}, None

    def close():
        if section and section["after"] and not section["deleted"]:
            found[section["after"]] = (None if section["added"] else section["before"] or section["after"],
                                       Change(section["hunks"]))

    while i < len(lines) and not lines[i].startswith(b"\0"):
        line = lines[i]
        i += 1
        if line.startswith(b"diff --git "):
            close()
            section = {"before": None, "after": None, "added": False, "deleted": False, "hunks": []}
        elif section is None:
            continue
        elif line.startswith(b"new file mode"):
            section["added"] = True
        elif line.startswith(b"deleted file mode"):
            section["deleted"] = True
        elif line.startswith((b"rename from ", b"--- a/", b'--- "a/')):
            name = unquoted(line[len(b"rename from "):] if line.startswith(b"rename") else line[4:])
            section["before"] = name if line.startswith(b"rename") else name[2:]
        elif line.startswith((b"rename to ", b"+++ b/", b'+++ "b/')):
            name = unquoted(line[len(b"rename to "):] if line.startswith(b"rename") else line[4:])
            section["after"] = name if line.startswith(b"rename") else name[2:]
        elif line.startswith(b"@@ "):
            found_hunk = HUNK.match(line.decode("latin-1"))
            if not found_hunk:
                raise ValueError("git printed a hunk read_patch doesn't read: %r" % line[:80])
            before, removed, after, added = [int(n) if n is not None else 1 for n in found_hunk.groups()]
            section["hunks"].append((before, removed, after, added))
            left = removed + added
            while left and i < len(lines):  # Its lines; "\ No newline at end of file" isn't one of them.
                left -= not lines[i].startswith(b"\\")
                i += 1
    close()
    return found, i


def nul_fields(stream):
    """The fields of git's output, each ending with a NUL, as git writes them."""
    rest = b""
    while True:
        chunk = stream.read1(65536)
        if not chunk:
            break
        fields = (rest + chunk).split(b"\0")
        rest = fields.pop()
        for field in fields:
            yield field
    if rest:
        yield rest


def lookback(repo, count, seconds):
    """The newest count commits that aren't merges, reachable from HEAD, as git log lists them (the heatmap's
    window when count is its -n), and the merges among them, in git log's order: each [hash, parents, committer's
    time, author, changes], changes the files a commit that isn't a merge changed, as (status, path, old path or
    None). With them, None if count were read, "all" if the history holds fewer, "time" if reading them took over
    seconds. Read as git writes them, so that reading stops there; git is stopped at seconds wherever it is, as
    where it says nothing for a long while, and the commit it was writing is left out, as it may be cut short."""
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(["git", "-C", repo] + LOOKBACK_LOG, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=errors, env=scoping.environment())
        stalled = []  # Whether git was stopped at seconds, wherever it was.
        timer = threading.Timer(seconds, lambda: stalled.append(process.kill()))
        timer.start()
        fields, found, single, stop, start = nul_fields(process.stdout), [], 0, None, time.time()
        whole = False  # Whether git's output was read to its end.
        try:
            for field in fields:
                head = field.lstrip(b"\n").decode("utf-8", "replace")
                if COMMIT_ID.match(head):
                    if single == count or time.time() - start > seconds:
                        stop = "time" if single < count else None
                        break
                    parents, stamp, author = [next(fields, b"").decode("utf-8", "replace") for _ in range(3)]
                    found.append([head, parents.split(), int(stamp) if re.match(r"-?\d+\Z", stamp) else 0, author,
                                  []])
                    single += len(found[-1][1]) < 2
                elif STATUS.match(head) and found:
                    path, old = next(fields, b""), None
                    if head[0] in "RC":
                        old, path = path, next(fields, b"")
                    found[-1][4].append((head[0], path.decode("utf-8", "replace"),
                                         None if old is None else old.decode("utf-8", "replace")))
                elif head:
                    raise ValueError("git log printed something lookback doesn't read: %r" % head[:80])
            else:
                whole, stop = True, "all" if single < count else None
        except ValueError:
            if not stalled:  # Else it's the field git was cut short in.
                raise
        finally:
            timer.cancel()
            if not whole:  # Stopped before git's end: what's left isn't needed.
                process.kill()
            process.stdout.close()
            ended = process.wait()
        if stalled:
            return found[:-1], "time"
        if whole and ended:
            errors.seek(0)
            raise NoHistory("git couldn't read the history: %s" % (
                " ".join(errors.read().decode("utf-8", "replace").split()) or "it ended with %d" % ended))
    return found, stop


def changes(repo, pairs, names, seconds):
    """The change to the files named in each pair, a commit and the parent it's diffed against (None at the root),
    read in one git call: per pair, read_patch's {path after: (path before or None, Change)}."""
    given = "".join(sha + (" " + parent if parent else "") + "\n" for sha, parent in pairs)
    try:
        result = scoping.git(repo, *(CHANGES + ["--"] + sorted(names)), input=given.encode(), timeout=seconds)
    except subprocess.TimeoutExpired:
        raise NoHistory("reading this file's changes in the lookback took over %d seconds; a smaller --lookback "
                        "reads fewer" % seconds)
    if result.returncode:
        raise NoHistory("git couldn't read this file's changes: %s" % " ".join(
            result.stderr.decode("utf-8", "replace").split()))
    lines, found, i = result.stdout.split(b"\n"), {}, 0
    for sha, parent in pairs:
        if i >= len(lines) or lines[i] != b"\0" + sha.encode():
            raise ValueError("git diff-tree printed no change for %s where changes expected one" % sha)
        found[(sha, parent)], i = read_patch(lines, i + 1)
    return found


def working_change(repo, path):
    """The working tree's change to the file at path against HEAD, as a Change, or None where there's none."""
    result = scoping.git(repo, *(WORKING + [path]))
    if result.returncode:
        raise NoHistory("git couldn't compare the file with HEAD: %s" % " ".join(
            result.stderr.decode("utf-8", "replace").split()))
    found = read_patch(result.stdout.split(b"\n"), 0)[0].get(path)
    return found[1] if found and found[1].hunks else None


def file_names(commits, names):
    """The names a file had in the commits: those given, and those it was renamed from, as far back as the renames
    go."""
    renames = [(new, old) for commit in commits for status, new, old in commit[4] if status == "R"]
    names, grew = set(names), True
    while grew:
        grew = False
        for new, old in renames:
            if new in names and old not in names:
                names.add(old)
                grew = True
    return names


def merge_renames(repo, pairs, names):
    """The files a merge's parents hold under other names, renamed to one of names in the merge's change, as
    git log -L finds a file there: renames found in the whole change, as the heatmap finds them, in one git call."""
    given = "".join("%s %s\n" % pair for pair in pairs)
    try:
        result = scoping.git(repo, "-c", "core.bigFileThreshold=512m", "diff-tree", "--stdin", "-r", "-z",
                             "--name-status", "-M", "-l1000", input=given.encode(), timeout=CHANGES_SECONDS)
    except subprocess.TimeoutExpired:
        raise NoHistory("reading the renames in the lookback's merges took over %d seconds; a smaller --lookback "
                        "reads fewer" % CHANGES_SECONDS)
    if result.returncode:
        raise NoHistory("git couldn't read the renames in a merge: %s" % " ".join(
            result.stderr.decode("utf-8", "replace").split()))
    fields, found = iter(result.stdout.split(b"\0")), set()
    for field in fields:
        status = field.decode("utf-8", "replace")
        if STATUS.match(status):
            paths = [next(fields, b"").decode("utf-8", "replace") for _ in range(2 if status[0] in "RC" else 1)]
            if status[0] == "R" and paths[1] in names:
                found.add(paths[0])
    return found


def followed(commits, found, path, spans):
    """Each span's commits: spans are lines (first, last) of the file at path in HEAD, or None, the last span the
    whole file; found, changes()'s. Each is followed back from HEAD through each commit's change as git log -L
    follows lines: lines added or removed above it move it; a change to a line of it, or lines removed between
    two of them, changes it (any change to the file, for the whole file); a rename is followed; and at a merge, it
    follows the first parent whose change leaves all its lines as they were, under whatever names they reach it,
    if one does, and every parent otherwise. It stops at a shallow clone's edge, a commit with no parents here and
    no change read. Per span, the commits that aren't merges that changed it, in order, each once; and of the whole
    file, the commits that added it, oldest last, or none where its lines go on past the lookback by another way,
    and the renames it went through, as (commit, old path, new path)."""
    index = dict((commit[0], k) for k, commit in enumerate(commits))
    waiting = Counter(parent for commit in commits for parent in commit[1] if parent in index)
    ready = [k for k, commit in enumerate(commits) if not waiting[commit[0]]]
    heapq.heapify(ready)
    whole = len(spans) - 1
    changed, added, renamed, past = [[] for _ in spans], [], [], [False]
    state = {commits[0][0]: dict(((n, path), (span,)) for n, span in enumerate(spans) if span)} if commits else {}

    def gather(parent, entries):
        if parent not in index or not entries:
            past[0] = past[0] or parent is not None and any(n == whole for n, _ in entries)
            return
        mine = state.get(parent)
        if mine is None:
            state[parent] = entries
            return
        for key, lines in entries.items():
            mine[key] = spans_joined(mine[key] + lines) if key in mine else lines

    while ready:
        sha, parents = commits[heapq.heappop(ready)][:2]
        for parent in parents:
            if parent in index:
                waiting[parent] -= 1
                if not waiting[parent]:
                    heapq.heappush(ready, index[parent])
        here = state.pop(sha, None)
        if not here:
            continue
        sides = [(parent, found.get((sha, parent)) or {}) for parent in parents or [None]]
        if len(sides) == 1 and not any(name in sides[0][1] for _, name in here):
            gather(sides[0][0], here)  # Nothing here changed: the lines go on as they are.
            continue
        names = defaultdict(dict)  # Per span, its lines under each name they reach this commit by.
        for (n, name), lines in here.items():
            names[n][name] = lines
        out = [{} for _ in sides]
        for n, lines_of in names.items():
            ways = [[] for _ in sides]  # Per parent, each name's (name there, lines there, whether changed).
            for way, (parent, change) in zip(ways, sides):
                for name, lines in lines_of.items():
                    there = change.get(name)
                    if there is None:
                        way.append((name, lines, False))
                    elif there[0] is None:
                        way.append((None, (), True))
                    else:
                        touched, before = through(there[1], lines)
                        way.append((there[0], before, touched or n == whole))
            touched = [any(t for _, _, t in way) for way in ways]
            if len(sides) == 1 and touched[0]:
                changed[n].append(sha)
                if n == whole:
                    added += [sha] if any(name is None for name, _, _ in ways[0]) else []
                    renamed += [(sha, old, new) for (old, _, _), new in zip(ways[0], lines_of)
                                if old is not None and old != new]
            kept = [k for k, t in enumerate(touched) if not t]
            for k in kept[:1] if kept else range(len(sides)):
                for name, before, _ in ways[k]:
                    if before:
                        key = (n, name)
                        out[k][key] = spans_joined(out[k][key] + before) if key in out[k] else before
        for (parent, _), entries in zip(sides, out):
            gather(parent, entries)
    return changed, [] if past[0] else added, renamed


def day(stamp):
    """A commit's local date, as the heatmap writes it, or ? for a time this system can't show."""
    try:
        return datetime.fromtimestamp(stamp).strftime("%Y-%m-%d")
    except (OverflowError, OSError, ValueError):
        return "?"


def bot_name(text):
    """--bot's type, the heatmap's."""
    import heatmap
    return heatmap.bot_name(text)


class History(object):
    """What --show's commits read of the repo's history, once for every file shown: the lookback, the commits in
    it that count for nothing, as the heatmap leaves them out, and a shallow clone's edge."""

    def __init__(self, repo, start, count, asked, bots):
        self.repo, self.start, self.count, self.asked, self.bots = repo, start, count, asked, bots
        self.head = scoping.git(repo, "rev-parse", "--verify", "--quiet", "HEAD^{commit}").returncode == 0
        self.read = None

    def lookback(self):
        """The lookback's commits, why it stopped where it did (lookback()'s), the shallow clone's edge, and the
        commits that count for nothing, each with why."""
        if self.read is None:
            import heatmap  # Its own readings of the commits it leaves out.
            commits, stop = lookback(self.repo, self.count, LOOKBACK_SECONDS)
            known = scoping.facts(self.start)
            places = (known["git_dir"], known["common"], known["shallow"])
            edge = heatmap.shallow_edge(self.repo, places)
            singles = [c for c in commits if len(c[1]) < 2 and c[0] not in edge]

            def matching(prefixes):
                whole = set(p for p in prefixes if len(p) >= 40)
                short = [p for p in prefixes if len(p) < 40]
                return set(c[0] for c in singles if c[0] in whole or any(c[0].startswith(p) for p in short))

            asked = set(self.asked) & set(c[0] for c in singles)
            listed = matching(heatmap.ignore_revs(self.repo)) - asked
            pages = heatmap.checklist_pages(heatmap.checklist_places(self.repo, places)[1])
            recorded = matching(set(sha for _, _, sha in heatmap.checklist_commits(pages)[0])) - asked - listed
            bots = set(c[0] for c in singles if heatmap.HOUSEKEEPING.search(c[3]) or any(
                n in c[3].lower() for n in self.bots)) - asked - listed - recorded
            why = dict([(sha, "asked") for sha in asked] + [(sha, "listed") for sha in listed] +
                       [(sha, "recorded") for sha in recorded] + [(sha, "bot") for sha in bots])
            self.read = commits, stop, edge, why
        return self.read

    def of(self, path, text, found, tracked):
        """--show's commits for a file whose working tree's text is text and functions found: per function, how
        many of the lookback's commits changed it, or None for one only the working tree has; and the lines that
        say what they count. Raises NoHistory saying why there are none."""
        spans, changed, added, renamed, change = self.changed(path, text, found, tracked)
        commits, stop, edge, why = self.lookback()
        counts = [None if span is None else sum(1 for sha in shas if sha not in why)
                  for span, shas in zip(spans, changed)]
        return counts[:-1], self.said(commits, stop, edge, why, set(changed[-1]), added, renamed, change,
                                      None in counts[:-1])

    def changed(self, path, text, found, tracked):
        """The commits that changed each function of a file, those left out included, of which of() counts the
        rest: its functions' lines in HEAD, and the whole file's last, each None where HEAD has none of it; per
        span, the commits that changed it; and followed()'s commits that added the file and renames, and the
        working tree's change, if any."""
        if not self.head:
            raise NoHistory("the repo has no commits yet")
        entry = scoping.run(self.repo, "--literal-pathspecs", "ls-tree", "-z", "HEAD", "--", path) or ""
        if not entry.endswith("\t%s\0" % path):
            raise NoHistory("git tracks it, but no commit has it yet" if tracked else "git doesn't track it")
        if entry.split(" ", 1)[0] in scoping.NOT_FILES:
            raise NoHistory("HEAD holds it as a symbolic link or a submodule, not as a file")
        change = working_change(self.repo, path)
        spans = [(first, last) for _, first, last, _, _ in found] + [
            (1, max(1, text.count("\n") + (not text.endswith("\n"))))]  # The whole file, as git counts its lines.
        if change:  # The working tree's lines, followed back to HEAD's.
            spans = [(change.before(first, False), change.before(last, True)) for first, last in spans]
            spans = [span if span[0] <= span[1] else None for span in spans]
        commits, stop, edge, why = self.lookback()
        merges = set(c[0] for c in commits if len(c[1]) > 1)
        names = file_names(commits, [path])
        while True:
            pairs = []
            for sha, parents, _, _, changed in commits:
                if len(parents) > 1:
                    pairs += [(sha, parent) for parent in parents]
                elif sha not in edge and any(new in names or old in names for _, new, old in changed):
                    pairs.append((sha, parents[0] if parents else None))
            found_changes = changes(self.repo, pairs, names, CHANGES_SECONDS) if pairs else {}
            # A merge's parent that holds the file under a name no commit here renamed it from, as where one branch
            # copied it and deleted its old name and another changed it there.
            across = [pair for pair in pairs if pair[1] and pair[0] in merges and any(
                found_changes[pair].get(name, (0,))[0] is None for name in names)]
            more = merge_renames(self.repo, across, names) - names if across else set()
            if not more:
                break
            names = file_names(commits, names | more)
        changed, added, renamed = followed(commits, found_changes, path, spans)
        return spans, changed, added, renamed, change

    def said(self, commits, stop, edge, why, mine, added, renamed, change, new):
        """The lines that say what a file's commits count: the lookback, and as needed, where the file was added or
        renamed in it, the commits that changed it left out, and the working tree's change."""
        singles = [c for c in commits if len(c[1]) < 2 and c[0] not in edge]
        stamps = dict((c[0], c[2]) for c in commits)
        if not singles:
            raise NoHistory("no commit could be read in %d seconds" % LOOKBACK_SECONDS if stop == "time" else
                            "the lookback holds no commit but where this shallow clone's history stops, which "
                            "looks as if it adds every file: `git fetch --unshallow` fetches the rest")
        n, shallow = len(singles), [c for c in commits if c[0] in edge]
        many = "%d commit%s" % (n, "" if n == 1 else "s")
        counted = sum(1 for sha in mine if sha not in why)
        lines = ["Commits: %s, %s (%s) back to %s (%s), those that changed each function's lines, followed back as "
                 "git log -L FIRST,LAST:FILE follows them; %s of them changed this file." % (
                     "of the repo's last %s" % many if stop is None else
                     "of the repo's last %s, as many of the %d asked as could be read in %d seconds" % (
                         many, self.count, LOOKBACK_SECONDS) if stop == "time" else
                     "of the %s this shallow clone holds, fewer than the %d asked" % (many, self.count)
                     if shallow else "of the repo's %s, its whole history, fewer than the %d asked" % (
                         many, self.count),
                     singles[0][0][:9], day(singles[0][2]), singles[-1][0][:9], day(singles[-1][2]),
                     counted or "none")]
        if shallow:
            lines[0] += " This is a shallow clone, so its history stops at %s (%s): `git fetch --unshallow` fetches " \
                        "the rest." % (shallow[0][0][:9], day(shallow[0][2]))
        facts = []
        if added:
            facts.append("It was added in %s (%s), inside the lookback, so its counts start there." % (
                added[-1][:9], day(stamps[added[-1]])))
        if renamed:
            facts.append("It's followed back through its rename%s from %s." % (
                "" if len(renamed) == 1 else "s", " and from ".join("%s in %s (%s)" % (
                    old, sha[:9], day(stamps[sha])) for sha, old, _ in renamed)))
        if facts:
            lines.append(" ".join(facts))
        left = Counter(why[sha] for sha in mine if sha in why)
        if left:
            import heatmap
            bots = Counter(c[3].rsplit(" <", 1)[0] for c in commits if c[0] in mine and why.get(c[0]) == "bot")
            kinds = (("asked", "asked"), ("listed", "in .git-blame-ignore-revs"),
                     ("recorded", "recorded on refactor checklists"),
                     ("bot", "by housekeeping bots (%s)" % ", ".join(
                         "%s %d" % (heatmap.printable(name), k) for name, k in bots.most_common())))
            lines.append("Left out of the counts, as the heatmap leaves them out, though their changes still move "
                         "the lines: of this file's commits, %s." % ", ".join(
                             "%d %s" % (left[kind], words) for kind, words in kinds if left[kind]))
        if change:
            lines.append("The working tree changes this file: each function is followed back to HEAD's lines "
                         "through that change, which counts for none%s; git log -L reads HEAD's lines." % (
                             ", and new marks one only the working tree has" if new else ""))
        return lines


def main():
    scoping.safe_output()
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog=__doc__.split("\n\n", 1)[1])
    parser.add_argument("scope", nargs="*", help="directories or globs to measure (default: everything)")
    parser.add_argument("-C", dest="repo", default=".", help="the repo (default: the current directory)")
    parser.add_argument("--ignore", action="append", default=[], metavar="GLOB",
                        help="more file globs to leave out (added to the defaults: %s)"
                             % ", ".join(scoping.DEFAULT_IGNORE))
    parser.add_argument("--test", action="append", default=[], metavar="GLOB",
                        help="more globs naming test files, matched with case against the name or the path "
                             "(added to the defaults: %s, and folders named %s)"
                             % (", ".join(scoping.TEST_NAMES), ", ".join(scoping.TEST_FOLDERS)))
    parser.add_argument("--not-test", action="append", default=[], metavar="GLOB",
                        help="globs naming files set aside as tests that aren't, matched as --test's are, such "
                             "as 'app/ABTest.php' or 'docs/spec/*': they're measured like the rest")
    parser.add_argument("--keep-tests", action="store_true",
                        help="measure test files, and the tests inside files, like the rest")
    parser.add_argument("--top", type=scoping.count(0), default=25, help="files to print (default 25)")
    parser.add_argument("--show", action="append", default=[], metavar="FILE",
                        help="list this file's functions, with the first and last line of each for git log -L and "
                             "how many recent commits changed it, instead of the table of files")
    parser.add_argument("--lookback", type=scoping.count(1), metavar="N",
                        help="with --show, the commits counted: the repo's latest N that aren't merges (default %d)"
                             % LOOKBACK)
    parser.add_argument("--exclude-commits", metavar="SHAS",
                        help="with --show, commits that count for nothing, as the heatmap's --exclude-commits leaves "
                             "them out: comma-separated, each a hash (7 or more characters, any case), a tag or a "
                             "branch")
    parser.add_argument("--bot", action="append", default=[], metavar="NAME", type=bot_name,
                        help="with --show, another bot whose commits count for nothing, those whose author's name or "
                             "email holds NAME, in any case, as the heatmap's --bot leaves them out")
    parser.add_argument("--list-tests", action="store_true",
                        help="list the files in the scope set aside as tests, each with why, instead of the table")
    args = parser.parse_args()
    if args.list_tests and args.show:
        parser.error("--list-tests lists the test files instead of the table, and --show lists a file's functions: "
                     "give one or the other")
    for given, flag, example in ((args.lookback, "--lookback", "N"), (args.exclude_commits, "--exclude-commits",
                                                                      "SHAS"), (args.bot, "--bot", "NAME")):
        if given and not args.show:
            parser.error("%s goes with --show: --show FILE %s %s" % (flag, flag, example))

    repo = scoping.toplevel(args.repo)
    tracked = scoping.tracked_files(repo)
    if not tracked:
        sys.exit("%s tracks no files yet, so there's nothing to measure." % os.path.basename(repo))
    history = None
    if args.show:
        import heatmap  # The heatmap's reading of --exclude-commits, which stops on one that names no commit.
        asked = heatmap.asked_commits(repo, args.exclude_commits or "").values()
        history = History(repo, args.repo, args.lookback or LOOKBACK, asked, [n.lower() for n in args.bot])
    args.scope = scoping.resolve(args.repo, repo, args.scope, tracked)
    patterns = scoping.DEFAULT_IGNORE + args.ignore
    shows = [scoping.show_path(args.repo, repo, p, tracked) for p in args.show]
    for path in shows:  # A file git tracks, or one in the working tree; any other is a mistake.
        if path not in tracked and not os.path.isfile(os.path.join(repo, path)):
            sys.exit(scoping.unknown_file(path, tracked, repo, "in its working tree"))
    in_scope = [p for p in tracked if scoping.in_scope(p, args.scope) and not scoping.ignored(p, patterns)]
    paths, own = scoping.leave_own_out(in_scope, tracked, args.scope)
    # Rust's test modules in files of their own, by the declarations that bring them in, which may be outside the
    # scope: read in every tracked .rs file of the working tree, where the scope or --show has one.
    rust = not args.keep_tests and any(p.endswith(".rs") for p in paths + shows)
    modules = scoping.rust_test_modules(tracked, lambda wanted: rust_texts(repo, wanted),
                                        scoping.tracked_links(repo)) if rust else {}
    tests = set() if args.keep_tests else set(
        p for p in paths if scoping.is_test(p, args.test, args.not_test, modules))
    # Those set aside by their declarations alone, so the output can say which.
    declared = sorted(p for p in tests if p in modules and not scoping.is_test(p, args.test, args.not_test))
    doubts = scoping.doubtful_tests(tests, paths, args.test, modules)
    paths = [p for p in paths if p not in tests]
    if args.list_tests:
        print("%s, scope: %s" % (os.path.basename(repo), " ".join(args.scope) or "(everything)"))
        print("Test files set aside: %s" % ("none, as --keep-tests measures them all." if args.keep_tests else
                                            "%d, each with why:" % len(tests) if tests else "none in the scope."))
        for path in sorted(tests):
            print("  %s: %s" % (path, scoping.test_reason(path, args.test, args.not_test, modules)))
        if doubts:
            print(doubts_said(doubts))
        differs_said(repo, rust)
        return

    measured, failed, unreadable, missing = {}, [], [], []
    within = {}  # Per file, the tests inside it that are set aside (functions' set_aside), where it has any.
    texts = {}  # The text of each file shown, whose functions' lines are followed back through the history.
    for path in sorted(set(paths + shows)):
        full = os.path.join(repo, path)
        if not os.path.isfile(full):
            missing += [path] if path in paths else []
            continue
        try:
            data = open(full, "rb").read()
        except OSError:
            unreadable.append(path)
            continue
        if b"\0" in data[:8000]:  # Binary, by git's own test.
            continue
        text = data.decode("utf-8", errors="replace")
        if path in shows:
            texts[path] = text
        # The tests inside a file are set aside as test files are; a test file, shown, is measured whole.
        aside = None if args.keep_tests or scoping.is_test(path, args.test, args.not_test, modules) else []
        try:
            measured[path] = functions(path, text, aside)
        except Exception:
            # The last line of defence: one file this doesn't foresee never stops a run. It's measured as its
            # non-blank lines, and the output names it, so the bug shows and can be reported.
            measured[path] = (sum(1 for line in text.split("\n") if line.strip()), None, None)
            failed.append(path)
            continue
        if aside:
            within[path] = aside
    in_paths = set(paths)

    by_language = defaultdict(lambda: ([], []))  # Per language, its files' lengths and its functions'.
    no_rule = Counter()
    for path, (lines, found, language) in measured.items():
        if path not in in_paths:
            continue
        if language is None:
            if path not in failed:
                no_rule[os.path.splitext(path)[1] or os.path.basename(path)] += 1
            continue
        files, funcs = by_language[language]
        files.append((lines, path))
        funcs.extend((f[3], "%s:%d %s" % (path, f[1], f[0])) for f in found)
    # Per language, the percentiles of its files' lengths and its functions'; and the cuts the bands use,
    # which are None where the percentiles lean on one file or function, so the reference points judge.
    cuts, judged, notes = {}, {}, defaultdict(list)
    for language, (files, funcs) in by_language.items():
        cuts[language] = (weighted([n for n, _ in files]), weighted([n for n, _ in funcs]))
        judged[language] = []
        for kind, things, percentiles in (("file", files, cuts[language][0]), ("function", funcs, cuts[language][1])):
            lean = leaning(things, kind)
            judged[language].append(None if lean else percentiles)
            if lean:
                closer, strong = REFERENCE[kind]
                notes[language].append(
                    "%s %ss: %s holds %d%% of the lines and is half as long again as any other, so the percentiles "
                    "lean on it. These are put in bands by the catalogue's reference points instead: >%d is over "
                    "%d code lines, worth a closer look; >%d is over %d, big."
                    % ((language, kind) + lean + (closer, closer, strong, strong)))

    print("%s, scope: %s" % (os.path.basename(repo), " ".join(args.scope) or "(everything)"))
    print("Lines are code lines: blank lines, lines that are only a comment and Python's docstrings are left out.")
    print("Weighted by lines: 90% of the code is in files, or functions, no longer than the 90th.")
    print("Bands: a file or function at least as long as a percentile, and over the floor of %d lines for a file "
          "and %d for a function, is in its band. The 80th and 90th are big; the 70th, worth a closer look."
          % (REFERENCE["file"][0], REFERENCE["function"][0]))
    if not args.keep_tests:
        print("Test files: %s%s." % ("%d set aside from the percentiles and the table" % len(tests)
                                     if tests else "none in the scope",
                                     scoping.rust_tests_said(declared, modules,
                                                             "--list-tests lists every one, with why")))
        differs_said(repo, rust)
    # The files in the scope with tests inside them, those with the most lines of them first.
    inside = sorted(((sum(part[2] for part in parts), path) for path, parts in within.items() if path in in_paths),
                    key=lambda kv: (-kv[0], kv[1]))
    if inside:
        count = sum(part[3] for _, path in inside for part in within[path])
        print("Tests inside files, set aside as test files are: %d code lines and %d function%s compiled only for "
              "tests (Rust's #[cfg(test)] items), in %s." % (
                  sum(n for n, _ in inside), count, "" if count == 1 else "s",
                  "%s (%d)" % inside[0][::-1] if len(inside) == 1 else "%d files: %s" % (
                      len(inside), a_few(["%s (%d)" % (path, n) for n, path in inside]))))
    if doubts:
        print(doubts_said(doubts))
    if own:
        print("This skill's own files, in %s, are left out; a scope naming that folder measures them."
              % " and ".join(f + "/" for f in own))
    print()
    print("%-11s %6s %6s   %-17s   %-17s" % ("", "files", "funcs", "   file lines", " function lines"))
    print("%-11s %6s %6s   %5s %5s %5s   %5s %5s %5s" % ("language", "", "", "70th", "80th", "90th",
                                                         "70th", "80th", "90th"))
    for language, (files, funcs) in sorted(by_language.items(), key=lambda kv: -sum(n for n, _ in kv[1][0])):
        print("%-11s %6d %6d   %5d %5d %5d   %5d %5d %5d" % tuple(
            [language, len(files), len(funcs)] + cuts[language][0] + cuts[language][1]))
    for language in sorted(by_language, key=lambda name: -sum(n for n, _ in by_language[name][0])):
        for note in notes[language]:
            print(note)
    if no_rule:
        print("Lines only, with no rule to find functions: %d file%s (%s)." % (
            sum(no_rule.values()), "" if sum(no_rule.values()) == 1 else "s",
            ", ".join("%s %d" % kv for kv in no_rule.most_common(8))))
    if failed:
        print("Finding the functions failed in %s, so %s measured as non-blank lines only, out of the percentiles: "
              "%s. That's a bug in measure.py, and the %s would help fix it." % (
                  "1 file" if len(failed) == 1 else "%d files" % len(failed),
                  "it's" if len(failed) == 1 else "they're", ", ".join(failed),
                  "file" if len(failed) == 1 else "files"))
    if unreadable:
        print("Couldn't read %s, so %s left out: %s." % (
            "1 file" if len(unreadable) == 1 else "%d files" % len(unreadable),
            "it's" if len(unreadable) == 1 else "they're", ", ".join(unreadable)))
    if missing:
        print("Not in the working tree, so not measured: %s." % not_there(repo, missing))
    print()

    def file_band(language, lines):
        return band(lines, judged[language][0], "file") if language in judged else None

    def function_band(language, length):
        return band(length, judged[language][1], "function") if language in judged else None

    if shows:
        for path in shows:
            if path in unreadable:
                print("%s: couldn't read it.\n" % path)
                continue
            if path not in measured:
                print("%s: not a text file in the working tree.\n" % path)
                continue
            lines, found, language = measured[path]
            if path in failed:
                print("%s: %d non-blank lines. Finding its functions failed, so it's measured as lines only; "
                      "that's a bug in measure.py, and this file would help fix it.\n" % (path, lines))
                continue
            if language is None:
                print("%s: %d code lines; no rule to find functions in this language.\n" % (path, lines))
                continue
            leans = language in judged and judged[language][1] is None
            print("%s: %s, %d code lines, band %s, %d functions (%s)" % (
                path, language, lines, file_band(language, lines) or "-", len(found),
                "%s functions: 70th %d, 80th %d, 90th %d lines%s" % (
                    (language,) + tuple(cuts[language][1]) + (
                        "; they lean on one function, so bands are by the reference points" if leans else "",))
                if language in cuts else "no %s file in the scope, so no percentiles to compare with" % language))
            if path in modules and not scoping.is_test(path, args.test, args.not_test) and \
                    scoping.is_test(path, args.test, args.not_test, modules):
                print("A test file: %s; measured whole here." % scoping.rust_test_reason(path, modules))
            parts = within.get(path, [])
            if parts:  # What its lines leave out, where, so the lines listed stay the file's own.
                spans = ["%d-%d" % part[:2] for part in parts]
                count = sum(part[3] for part in parts)
                print("Set aside as tests: lines %s, %d code lines and %d function%s compiled only for tests "
                      "(#[cfg(test)]); --keep-tests lists them." % (
                          spans[0] if len(spans) == 1 else ", ".join(spans[:-1]) + " and " + spans[-1],
                          sum(part[2] for part in parts), count, "" if count == 1 else "s"))
            # How many of the lookback's commits changed each function, or why there are no counts.
            try:
                counts, said = history.of(path, texts[path], found, path in tracked)
            except NoHistory as e:
                counts, said = None, ["Commits: none, as %s." % e]
            except Exception:  # As where finding a file's functions fails: the listing comes out anyway.
                counts, said = None, ["Commits: counting them failed, so there are none. That's a bug in measure.py, "
                                      "and this file would help fix it."]
            for line in said:
                print(line)
            # The first and last lines, as git log -L FIRST,LAST:FILE takes them.
            spans = ["%d-%d" % (f[1], f[2]) for f in found]
            width = max([len("first-last")] + [len(s) for s in spans])
            print("%*s %6s %8s %5s%s  function" % (width, "first-last", "lines", "deepest", "band",
                                                   "" if counts is None else " %8s" % "commits"))
            for k, (span, (name, first, last, length, deepest)) in enumerate(zip(spans, found)):
                print("%*s %6d %8d %5s%s  %s" % (width, span, length, deepest, function_band(language, length) or "-",
                                                 "" if counts is None else " %8s" % (
                                                     "new" if counts[k] is None else counts[k]), name))
            print()
        return

    rows = sorted(((p,) + m for p, m in measured.items() if p in in_paths), key=lambda r: (-r[1], r[0]))
    print("%6s %5s %6s %8s %5s %8s  file (its longest function)" % ("lines", "band", "funcs", "longest", "long",
                                                                    "deepest"))
    for path, lines, found, language in rows[:args.top]:
        if language is None:
            print("%6d %5s %6s %8s %5s %8s  %s (lines only)" % (lines, "-", "-", "-", "-", "-", path))
            continue
        longest = max(found, key=lambda f: f[3]) if found else None
        print("%6d %5s %6d %8s %5d %8d  %s%s" % (
            lines, file_band(language, lines) or "-", len(found), longest[3] if longest else "-",
            sum(1 for f in found if function_band(language, f[3]) in BIG), max([0] + [f[4] for f in found]),
            path, " (%s:%d)" % (longest[0], longest[1]) if longest else ""))
    if len(rows) > args.top:
        print("  ... %d more files" % (len(rows) - args.top))


if __name__ == "__main__":
    scoping.guard(main)
