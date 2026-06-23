class RGeneratorVisitor:

    def visit(self, node):
        method_name = f"visit_{type(node).__name__}"

        visitor = getattr(
            self,
            method_name,
            self.generic_visit
        )

        return visitor(node)

    def generic_visit(self, node):
        raise NotImplementedError(
            f"No visitor implemented for {type(node).__name__}"
        )