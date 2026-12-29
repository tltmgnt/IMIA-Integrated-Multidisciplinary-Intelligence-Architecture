// Independent bounded C++17 text-DRAT checker.
// This implementation intentionally does not call or share code with the Rust checker.
#include <algorithm>
#include <charconv>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace drat17 {
using Lit = std::int64_t;
using Clause = std::vector<Lit>;
using Database = std::vector<Clause>;

constexpr std::size_t kMaxInputBytes = 64U * 1024U * 1024U;
constexpr std::size_t kMaxVariables = 100000U;
constexpr std::size_t kMaxClauses = 1000000U;
constexpr std::size_t kMaxLiterals = 10000000U;
constexpr std::size_t kMaxProofRecords = 2000000U;

struct LimitsError : std::runtime_error { using std::runtime_error::runtime_error; };

std::string read_file(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("cannot open input: " + path);
    std::string data;
    data.reserve(4096);
    char buffer[8192];
    while (in.read(buffer, sizeof(buffer)) || in.gcount() > 0) {
        const auto n = static_cast<std::size_t>(in.gcount());
        if (data.size() > kMaxInputBytes - n) throw LimitsError("input exceeds 64 MiB limit");
        data.append(buffer, n);
    }
    return data;
}

std::vector<std::string> tokens(std::string_view text, bool proof_mode) {
    std::vector<std::string> out;
    std::istringstream lines{std::string(text)};
    std::string line;
    while (std::getline(lines, line)) {
        const auto first = line.find_first_not_of(" \t\r");
        if (first == std::string::npos) continue;
        if (proof_mode && line.compare(first, 1, "c") == 0) continue;
        if (!proof_mode && line.compare(first, 1, "c") == 0) continue;
        std::istringstream words(line.substr(first));
        std::string word;
        while (words >> word) out.push_back(word);
    }
    return out;
}

Lit parse_integer(const std::string& token, const char* what) {
    Lit value = 0;
    const char* begin = token.data();
    const char* end = begin + token.size();
    const auto parsed = std::from_chars(begin, end, value);
    if (parsed.ec != std::errc{} || parsed.ptr != end)
        throw std::runtime_error(std::string("malformed ") + what + ": " + token);
    if (value == std::numeric_limits<Lit>::min())
        throw std::runtime_error(std::string(what) + " magnitude overflows");
    return value;
}

bool tautology(const Clause& clause) {
    std::set<Lit> seen;
    for (Lit lit : clause) {
        if (seen.count(-lit) != 0U) return true;
        seen.insert(lit);
    }
    return false;
}

struct Formula { std::size_t variables{}; Database clauses; };

Formula parse_dimacs(std::string_view source) {
    const auto ts = tokens(source, false);
    if (ts.size() < 4U || ts[0] != "p" || ts[1] != "cnf")
        throw std::runtime_error("expected DIMACS 'p cnf' header");
    const Lit nv = parse_integer(ts[2], "variable count");
    const Lit nc = parse_integer(ts[3], "clause count");
    if (nv < 0 || static_cast<std::uint64_t>(nv) > kMaxVariables ||
        nc < 0 || static_cast<std::uint64_t>(nc) > kMaxClauses)
        throw LimitsError("DIMACS header exceeds bounded profile");
    Formula result;
    result.variables = static_cast<std::size_t>(nv);
    Clause clause;
    std::size_t total_literals = 0;
    for (std::size_t i = 4; i < ts.size(); ++i) {
        const Lit lit = parse_integer(ts[i], "DIMACS literal");
        if (lit == 0) {
            if (tautology(clause)) throw std::runtime_error("tautological DIMACS clause");
            std::set<Lit> unique(clause.begin(), clause.end());
            if (unique.size() != clause.size()) throw std::runtime_error("duplicate DIMACS literal");
            result.clauses.push_back(clause);
            clause.clear();
            if (result.clauses.size() > kMaxClauses) throw LimitsError("too many clauses");
        } else {
            const auto magnitude = static_cast<std::uint64_t>(lit < 0 ? -lit : lit);
            if (magnitude > result.variables) throw std::runtime_error("DIMACS literal out of range");
            if (++total_literals > kMaxLiterals) throw LimitsError("too many DIMACS literals");
            clause.push_back(lit);
        }
    }
    if (!clause.empty()) throw std::runtime_error("unterminated DIMACS clause");
    if (result.clauses.size() != static_cast<std::size_t>(nc))
        throw std::runtime_error("DIMACS clause count mismatch");
    return result;
}

bool rup(const Database& db, const Clause& candidate, std::size_t vars) {
    std::vector<std::int8_t> assignment(vars + 1U, 0);
    auto assign = [&assignment](Lit lit) {
        const auto v = static_cast<std::size_t>(lit < 0 ? -lit : lit);
        const std::int8_t value = lit > 0 ? 1 : -1;
        if (assignment[v] == -value) return -1;
        if (assignment[v] == 0) { assignment[v] = value; return 1; }
        return 0;
    };
    for (Lit lit : candidate) {
        const int status = assign(-lit);
        if (status < 0) return true;
    }
    bool changed = true;
    while (changed) {
        changed = false;
        for (const auto& clause : db) {
            if (tautology(clause)) continue;
            bool satisfied = false;
            std::size_t open = 0;
            Lit last = 0;
            for (Lit lit : clause) {
                const auto v = static_cast<std::size_t>(lit < 0 ? -lit : lit);
                const auto val = assignment[v];
                if ((lit > 0 && val == 1) || (lit < 0 && val == -1)) { satisfied = true; break; }
                if (val == 0) { ++open; last = lit; }
            }
            if (satisfied) continue;
            if (open == 0U) return true;
            if (open == 1U) {
                const int status = assign(last);
                if (status < 0) return true;
                if (status > 0) changed = true;
            }
        }
    }
    return false;
}

bool rat(const Database& db, const Clause& candidate, std::size_t vars) {
    if (candidate.empty()) return rup(db, candidate, vars);
    const Lit pivot = candidate.front();
    for (const auto& other : db) {
        if (tautology(other) ||
            std::find(other.begin(), other.end(), -pivot) == other.end()) continue;
        Clause resolvent;
        for (Lit lit : candidate) if (lit != pivot) resolvent.push_back(lit);
        for (Lit lit : other) if (lit != -pivot) resolvent.push_back(lit);
        if (tautology(resolvent)) continue;
        std::sort(resolvent.begin(), resolvent.end());
        resolvent.erase(std::unique(resolvent.begin(), resolvent.end()), resolvent.end());
        if (!rup(db, resolvent, vars)) return false;
    }
    return true;
}

bool same_clause(const Clause& a, const Clause& b) {
    if (a.size() != b.size()) return false;
    Clause x = a, y = b;
    std::sort(x.begin(), x.end());
    std::sort(y.begin(), y.end());
    return x == y;
}

struct Report { std::size_t additions{}, deletions{}, ignored_deletions{}; };

Report verify(std::string_view source, std::string_view proof) {
    Formula formula = parse_dimacs(source);
    const auto ts = tokens(proof, true);
    Database db = formula.clauses;
    Report report;
    std::size_t cursor = 0;
    bool empty_derived = false;
    std::size_t records = 0;
    while (cursor < ts.size() && !empty_derived) {
        if (++records > kMaxProofRecords) throw LimitsError("proof record limit exceeded");
        bool deletion = false;
        if (ts[cursor] == "d") { deletion = true; ++cursor; }
        Clause clause;
        bool terminated = false;
        while (cursor < ts.size()) {
            const Lit lit = parse_integer(ts[cursor++], "proof literal");
            if (lit == 0) { terminated = true; break; }
            const auto magnitude = static_cast<std::uint64_t>(lit < 0 ? -lit : lit);
            if (magnitude > formula.variables) throw std::runtime_error("proof literal out of DIMACS range");
            if (std::find(clause.begin(), clause.end(), lit) != clause.end())
                throw std::runtime_error("duplicate proof literal");
            if (std::find(clause.begin(), clause.end(), -lit) != clause.end())
                throw std::runtime_error("tautological proof clause");
            clause.push_back(lit);
            if (clause.size() > kMaxLiterals) throw LimitsError("proof clause too large");
        }
        if (!terminated) throw std::runtime_error("truncated proof record: missing zero");
        if (deletion) {
            // DRAT-trim ignores unit-clause deletion instructions by design.
            // Preserve unit clauses so later RUP checks see the same database.
            if (clause.size() == 1U) {
                ++report.ignored_deletions;
            } else {
                const auto it = std::find_if(db.begin(), db.end(),
                    [&clause](const Clause& old) { return same_clause(old, clause); });
                if (it == db.end()) ++report.ignored_deletions;
                else { db.erase(it); ++report.deletions; }
            }
        } else {
            if (!rup(db, clause, formula.variables) && !rat(db, clause, formula.variables))
                throw std::runtime_error("addition is neither RUP nor RAT");
            empty_derived = clause.empty();
            db.push_back(clause);
            ++report.additions;
        }
        if (db.size() > kMaxClauses) throw LimitsError("active clause limit exceeded");
    }
    if (!empty_derived) throw std::runtime_error("proof did not derive terminal empty clause");

    // The selected strict IMIA text profile ignores the semantics of records
    // after the first empty clause, but does not treat malformed/truncated
    // bytes as comments. DRAT-trim's backward and forward modes differ on
    // malformed suffixes; keep this parser's syntax-only validation explicit.
    // Do not mutate the database or attempt further RUP/RAT checks here.
    while (cursor < ts.size()) {
        if (++records > kMaxProofRecords) throw LimitsError("proof record limit exceeded");
        bool deletion = false;
        if (ts[cursor] == "d") { deletion = true; ++cursor; }
        Clause suffix_clause;
        bool terminated = false;
        while (cursor < ts.size()) {
            const Lit lit = parse_integer(ts[cursor++], "proof literal");
            if (lit == 0) { terminated = true; break; }
            const auto magnitude = static_cast<std::uint64_t>(lit < 0 ? -lit : lit);
            if (magnitude > formula.variables)
                throw std::runtime_error("proof literal " + std::to_string(lit) +
                    " out of DIMACS range 1.." + std::to_string(formula.variables));
            if (std::find(suffix_clause.begin(), suffix_clause.end(), lit) != suffix_clause.end())
                throw std::runtime_error("duplicate proof literal");
            if (std::find(suffix_clause.begin(), suffix_clause.end(), -lit) != suffix_clause.end())
                throw std::runtime_error("tautological proof clause");
            suffix_clause.push_back(lit);
            if (suffix_clause.size() > kMaxLiterals) throw LimitsError("proof clause too large");
        }
        if (!terminated) throw std::runtime_error("truncated proof record: missing zero");
        (void)deletion;
    }
    return report;
}

bool self_test() {
    const std::string unsat = "c two contradictory units\np cnf 1 2\n1 0\n-1 0\n";
    if (verify(unsat, "c terminal empty clause\n0\n").additions != 1U) return false;
    if (verify(unsat, "d 0\n0\n").ignored_deletions != 1U) return false;
    const auto existing_unit_delete = verify("p cnf 2 3\n1 0\n-1 0\n2 0\n", "d 2 0\n0\n");
    if (existing_unit_delete.ignored_deletions != 1U || existing_unit_delete.deletions != 0U) return false;
    const auto unit_delete = verify(unsat, "d 1 0\n0\n");
    if (unit_delete.ignored_deletions != 1U || unit_delete.deletions != 0U) return false;
    const std::string duplicate_non_unit =
        "p cnf 2 4\n1 2 0\n1 2 0\n-1 0\n-2 0\n";
    auto rejects = [](const std::string& cnf, const std::string& drat) {
        try { (void)verify(cnf, drat); return false; }
        catch (const std::exception&) { return true; }
    };
    if (verify(duplicate_non_unit, "d 1 2 0\n0\n").deletions != 1U) return false;
    if (!rejects(duplicate_non_unit, "d 1 2 0\nd 2 1 0\n0\n")) return false;
    if (verify(unsat, "0\n").additions != 1U) return false;
    // DRAT-trim ignores well-formed records after the empty clause, but
    // malformed or truncated suffix records must still fail closed.
    if (verify(unsat, "0\n1 0\nd 1 0\n").additions != 1U) return false;
    if (!rejects(unsat, "0\nnot-a-literal\n")) return false;
    if (!rejects(unsat, "0\n1\n")) return false;
    if (verify(unsat, "\n c comment\n0\n").additions != 1U) return false;
    if (verify("p cnf 2 3\n1 2 0\n1 0\n-1 0\n", "d\n2 1\n0\n0\n").deletions != 1U) return false;
    const Database rat_db{{-1, 2}, {2}};
    if (rup(rat_db, {1, 3}, 3U)) return false;
    if (!rat(rat_db, {1, 3}, 3U)) return false;
    if (rat(Database{{-1, 2}}, {1, 3}, 3U)) return false;
    if (!rejects("p cnf 1 1\n1 0\n", "0\n")) return false; // satisfiable source
    if (!rejects(unsat, "1 x 0\n0\n")) return false;
    if (!rejects(unsat, "1 0\n")) return false;
    if (!rejects(unsat, "2 0\n0\n")) return false;
    if (!rejects(unsat, "-2 0\n0\n")) return false;
    if (!rejects(unsat, "1 1 0\n0\n")) return false;
    if (!rejects(unsat, "1 -1 0\n0\n")) return false;
    // Once the first empty clause is reached, later valid records are ignored.
    if (verify(unsat, "0\n0\n").additions != 1U) return false;
    if (!rejects("p cnf 1 2\n1 0\n", "0\n")) return false; // bad header count
    return true;
}
} // namespace drat17

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--self-test") {
            if (!drat17::self_test()) { std::cerr << "self-test failed\n"; return 1; }
            std::cout << "cpp17-drat-self-test: passed\n";
            return 0;
        }
        if (argc != 3) {
            std::cerr << "usage: drat17-checker <formula.cnf> <proof.drat>\n"
                         "       drat17-checker --self-test\n";
            return 2;
        }
        const auto cnf = drat17::read_file(argv[1]);
        const auto proof = drat17::read_file(argv[2]);
        const auto report = drat17::verify(cnf, proof);
        std::cout << "verified_unsat_certificate\n"
                  << "additions=" << report.additions << "\n"
                  << "deletions=" << report.deletions << "\n"
                  << "ignored_deletions=" << report.ignored_deletions << "\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "rejected: " << error.what() << "\n";
        return 1;
    }
}
