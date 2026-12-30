import IMIA
import IMIA.DependencyExport

/-!
E14 repository-scope declaration export.

Importing IMIA loads the aggregate formal-library dependency graph. The
exporter enumerates source-located declarations from IMIA-origin modules and
emits an explicit scope summary for declarations without source ranges.
-/

#imia_deps_all
