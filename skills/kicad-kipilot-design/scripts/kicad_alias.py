"""Nombres de simbolos y huellas que KiCad cambio entre versiones (7 -> 8/9/10).
Los scripts prueban el nombre pedido y, si no existe en la biblioteca instalada, sus equivalentes."""
SYM = [("DE9_Receptacle", "DE9_Socket"), ("DE9_Plug", "DE9_Pins"), ("DB9_Female", "DE9_Socket"), ("DB9_Male", "DE9_Pins")]
FP = [("_Female_", "_Socket_"), ("_Male_", "_Pins_")]

def candidatos(nombre, tabla):
    out = [nombre]
    for a, b in tabla:
        for x, y in ((a, b), (b, a)):
            if x in nombre:
                c = nombre.replace(x, y)
                if c not in out: out.append(c)
    return out
