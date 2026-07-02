import sys
import re
import pprint

class WhileCompiler:
    def __init__(self, source_code):
        self.source_code = source_code
        self.tokens = []
        self.position = 0
        self.symbol_table = {}
        self.temp_counter = 0
        self.label_counter = 0
        self.tac_lines = []
        self.ast = None

    def new_temp(self):
        self.temp_counter += 1
        return f"t{self.temp_counter}"
    
    def new_label(self):
        self.label_counter += 1
        return f"L{self.label_counter}"

    # ============ 1. LEKSIKAL ============
    def lexical_analysis(self):
        pattern = r'\s*(while|if|else|{|}|\(|\)|<=|>=|==|!=|<|>|=|\+|\-|\*|/|;|[a-zA-Z_][a-zA-Z0-9_]*|[0-9]+)'
        self.tokens = re.findall(pattern, self.source_code)
        return self.tokens

    def peek(self):
        if self.position < len(self.tokens):
            return self.tokens[self.position]
        return None

    def consume(self, expected=None):
        token = self.peek()
        if expected and token != expected:
            raise SyntaxError(f"Error sintaksis: diharapkan '{expected}', tetapi mendapat '{token}' di posisi {self.position}")
        self.position += 1
        return token

    # ============ 2. SINTAKSIS + SEMANTIK ============
    def parse(self):
        self.position = 0
        self.ast = self.parse_while()
        if self.peek() is not None:
            raise SyntaxError(f"Token tidak terduga: {self.peek()}")
        return self.ast

    def parse_while(self):
        self.consume('while')
        self.consume('(')
        condition = self.parse_condition()
        self.consume(')')
        self.consume('{')
        statements = self.parse_statements()
        self.consume('}')
        return {'type': 'while', 'condition': condition, 'body': statements}

    def parse_condition(self):
        left = self.consume()
        if not self.is_identifier(left):
            raise SyntaxError(f"Expected identifier in condition, got {left}")
        op = self.consume()
        if op not in ['<', '>', '<=', '>=', '==', '!=']:
            raise SyntaxError(f"Expected comparison operator, got {op}")
        right = self.consume()
        if not (self.is_identifier(right) or self.is_number(right)):
            raise SyntaxError(f"Expected identifier or number, got {right}")
        
        if self.is_identifier(left):
            self.check_initialized(left)
        if self.is_identifier(right):
            self.check_initialized(right)
            
        return {'type': 'condition', 'left': left, 'op': op, 'right': right}

    def parse_statements(self):
        stmts = []
        while self.peek() and self.peek() != '}':
            stmt = self.parse_assignment()
            stmts.append(stmt)
            if self.peek() == '}':
                break
        return stmts

    def parse_assignment(self):
        left = self.consume()
        if not self.is_identifier(left):
            raise SyntaxError(f"Expected identifier in assignment, got {left}")
        self.consume('=')
        self.symbol_table[left] = True
        expr = self.parse_expression()
        return {'type': 'assign', 'left': left, 'right': expr}

    def parse_expression(self):
        left = self.consume()
        if not (self.is_identifier(left) or self.is_number(left)):
            raise SyntaxError(f"Expected identifier or number, got {left}")
        
        if self.peek() in ['+', '-', '*', '/']:
            op = self.consume()
            right = self.consume()
            if not (self.is_identifier(right) or self.is_number(right)):
                raise SyntaxError(f"Expected identifier or number, got {right}")
            
            if self.is_identifier(left):
                self.check_initialized(left)
            if self.is_identifier(right):
                self.check_initialized(right)
                
            return {'type': 'binop', 'left': left, 'op': op, 'right': right}
        else:
            if self.is_identifier(left):
                self.check_initialized(left)
            return {'type': 'atomic', 'value': left}

    def check_initialized(self, var):
        if self.is_identifier(var) and var not in self.symbol_table:
            print(f"  [SEMANTIK WARNING] Variabel '{var}' digunakan sebelum diinisialisasi!")

    def is_identifier(self, token):
        return token is not None and re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', token)

    def is_number(self, token):
        return token is not None and re.match(r'^[0-9]+$', token)

    # ============ 3. GENERASI TAC ============
    def generate_tac_from_ast(self, ast_node=None):
        if ast_node is None:
            ast_node = self.ast
        
        self.tac_lines = []
        self.temp_counter = 0
        self.label_counter = 0
        
        start_label = self.new_label()
        end_label = self.new_label()
        
        self.tac_lines.append(f"{start_label}:")
        cond_code, cond_var = self.gen_condition(ast_node['condition'])
        self.tac_lines.extend(cond_code)
        self.tac_lines.append(f"ifFalse {cond_var} goto {end_label}")
        
        for stmt in ast_node['body']:
            body_code = self.gen_statement(stmt)
            self.tac_lines.extend(body_code)
            
        self.tac_lines.append(f"goto {start_label}")
        self.tac_lines.append(f"{end_label}:")
        
        return "\n".join(self.tac_lines)

    def gen_condition(self, cond):
        left = cond['left']
        right = cond['right']
        op = cond['op']
        temp = self.new_temp()
        return [f"{temp} = {left} {op} {right}"], temp

    def gen_statement(self, stmt):
        if stmt['type'] == 'assign':
            left = stmt['left']
            right = stmt['right']
            if right['type'] == 'atomic':
                return [f"{left} = {right['value']}"]
            elif right['type'] == 'binop':
                temp = self.new_temp()
                l = right['left']
                r = right['right']
                op = right['op']
                return [f"{temp} = {l} {op} {r}", f"{left} = {temp}"]
        return []


# ============ MAIN PROGRAM ============
if __name__ == "__main__":
    print("="*60)
    print(" TUGAS KOMPILASI - REPRESENTASI PERULANGAN WHILE")
    print("="*60)
    
    # Ambil input dari command line, atau minta input manual
    if len(sys.argv) > 1:
        source_code = sys.argv[1]
    else:
        source_code = input("\n Masukkan kode while (contoh: while ( a < 5 ) { a = a + 1 }): ")
    
    print(f"\n Source Code Masukan: {source_code}\n")
    
    compiler = WhileCompiler(source_code)
    
    # 1. Lexical
    tokens = compiler.lexical_analysis()
    print("1  HASIL ANALISIS LEKSIKAL (TOKEN):")
    print(f"   {tokens}\n")
    
    # 2. Syntax + Semantic
    print("2  ANALISIS SINTAKSIS & SEMANTIK:")
    try:
        ast = compiler.parse()
        print("    Abstract Syntax Tree (AST):")
        pprint.pprint(ast, indent=2)
        print("\n   Symbol Table (Variabel yang sudah terdefinisi):")
        print(f"   {compiler.symbol_table}")
    except SyntaxError as e:
        print(f"   ERROR: {e}")
        exit()
    print()
    
    # 3. TAC
    print("3️ GENERASI THREE-ADDRESS CODE (TAC):")
    tac = compiler.generate_tac_from_ast()
    print(tac)
    print()
    
    print("="*60)
    print(" SIMULASI PROSES KOMPILASI SELESAI")
    print("="*60)