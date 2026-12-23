import Lean

namespace Fixture
theorem c (p : Prop) (h : p) : p := h
theorem a (p : Prop) (h : p) : p := c p h
theorem b (p : Prop) (h : p) : p := c p h
theorem root (p : Prop) (h : p) : p := a p (b p h)
end Fixture
