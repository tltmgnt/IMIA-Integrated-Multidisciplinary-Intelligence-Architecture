// Independent C++17 checker for finite DIMACS-CNF SAT witnesses.
// This program verifies SAT assignments only. An UNSAT status is not a proof.
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct Formula {
    std::uint64_t variables = 0;
    std::uint64_t declared_clauses = 0;
    std::vector<std::vector<int>> clauses;
};

std::uint64_t parse_count(const std::string& token, const std::string& label) {
    std::size_t used = 0;
    unsigned long long value = 0;
    try {
        value = std::stoull(token, &used, 10);
    } catch (const std::exception&) {
        throw std::runtime_error("invalid " + label + ": " + token);
    }
    if (used != token.size()) throw std::runtime_error("invalid " + label + ": " + token);
    return static_cast<std::uint64_t>(value);
}

long long parse_integer(const std::string& token, const std::string& label) {
    std::size_t used = 0;
    long long value = 0;
    try {
        value = std::stoll(token, &used, 10);
    } catch (const std::exception&) {
        throw std::runtime_error("invalid " + label + ": " + token);
    }
    if (used != token.size()) throw std::runtime_error("invalid " + label + ": " + token);
    return value;
}

Formula read_dimacs(const std::string& path) {
    std::ifstream input(path);
    if (!input) throw std::runtime_error("cannot open CNF file: " + path);

    Formula formula;
    bool have_header = false;
    std::vector<int> current_clause;
    std::string line;
    std::size_t line_number = 0;

    while (std::getline(input, line)) {
        ++line_number;
        std::istringstream row(line);
        std::string first;
        if (!(row >> first)) continue;
        if (first == "c") continue;

        if (first == "p") {
            if (have_header || !formula.clauses.empty() || !current_clause.empty()) {
                throw std::runtime_error("misplaced or duplicate DIMACS header at line " +
                                         std::to_string(line_number));
            }
            std::string kind, vars, clauses, extra;
            if (!(row >> kind >> vars >> clauses) || (row >> extra) || kind != "cnf") {
                throw std::runtime_error("expected exactly: p cnf <variables> <clauses>");
            }
            formula.variables = parse_count(vars, "variable count");
            formula.declared_clauses = parse_count(clauses, "clause count");
            if (formula.variables > static_cast<std::uint64_t>(std::numeric_limits<int>::max())) {
                throw std::runtime_error("variable count exceeds supported signed literal range");
            }
            have_header = true;
            continue;
        }

        if (!have_header) throw std::runtime_error("clause data appears before DIMACS header");
        std::string token = first;
        do {
            const long long literal = parse_integer(token, "literal");
            if (literal == 0) {
                formula.clauses.push_back(current_clause);
                current_clause.clear();
            } else {
                if (literal == std::numeric_limits<long long>::min()) {
                    throw std::runtime_error("literal magnitude overflows");
                }
                const auto variable = static_cast<std::uint64_t>(literal < 0 ? -literal : literal);
                if (variable == 0 || variable > formula.variables) {
                    throw std::runtime_error("literal index is outside declared variable range");
                }
                current_clause.push_back(static_cast<int>(literal));
            }
        } while (row >> token);
    }

    if (!have_header) throw std::runtime_error("missing DIMACS header");
    if (!current_clause.empty()) throw std::runtime_error("final clause is missing its zero terminator");
    if (formula.clauses.size() != formula.declared_clauses) {
        throw std::runtime_error("parsed clause count differs from DIMACS header");
    }
    return formula;
}

std::vector<bool> read_assignment(const std::string& path, std::uint64_t variables) {
    std::ifstream input(path);
    if (!input) throw std::runtime_error("cannot open assignment file: " + path);

    std::vector<int> values(static_cast<std::size_t>(variables) + 1, 0);
    bool have_status = false;
    bool sat_status = false;
    std::string line;
    std::size_t line_number = 0;

    while (std::getline(input, line)) {
        ++line_number;
        std::istringstream row(line);
        std::string marker;
        if (!(row >> marker)) continue;
        if (marker == "c") continue;
        if (marker == "s") {
            std::string status, extra;
            if (have_status || !(row >> status) || (row >> extra)) {
                throw std::runtime_error("invalid or duplicate solver status at line " +
                                         std::to_string(line_number));
            }
            have_status = true;
            sat_status = (status == "SATISFIABLE" || status == "SAT");
            if (status == "UNSATISFIABLE" || status == "UNSAT") {
                throw std::runtime_error("UNSAT status is not a checkable proof certificate");
            }
            if (!sat_status) throw std::runtime_error("solver status is not SATISFIABLE");
        } else if (marker == "v") {
            if (!have_status || !sat_status) {
                throw std::runtime_error("assignment appears before SATISFIABLE status at line " +
                                         std::to_string(line_number));
            }
            std::string token;
            bool terminated = false;
            while (row >> token) {
                const long long literal = parse_integer(token, "assignment literal");
                if (literal == 0) {
                    terminated = true;
                    std::string extra;
                    if (row >> extra) throw std::runtime_error("tokens after assignment terminator");
                    break;
                }
                if (literal == std::numeric_limits<long long>::min()) {
                    throw std::runtime_error("assignment literal magnitude overflows");
                }
                const auto variable = static_cast<std::uint64_t>(literal < 0 ? -literal : literal);
                if (variable == 0 || variable > variables) {
                    throw std::runtime_error("assignment variable is outside formula range");
                }
                const int value = literal > 0 ? 1 : -1;
                int& slot = values[static_cast<std::size_t>(variable)];
                if (slot != 0 && slot != value) {
                    throw std::runtime_error("contradictory assignment for variable " +
                                             std::to_string(variable));
                }
                if (slot == value) {
                    throw std::runtime_error("duplicate assignment for variable " +
                                             std::to_string(variable));
                }
                slot = value;
            }
            if (!terminated) throw std::runtime_error("assignment line is missing zero terminator");
        } else {
            throw std::runtime_error("unexpected assignment record at line " +
                                     std::to_string(line_number));
        }
    }

    if (!have_status || !sat_status) throw std::runtime_error("missing SATISFIABLE status");
    std::vector<bool> assignment(static_cast<std::size_t>(variables), false);
    for (std::uint64_t variable = 1; variable <= variables; ++variable) {
        const int value = values[static_cast<std::size_t>(variable)];
        if (value == 0) {
            throw std::runtime_error("assignment omits variable " + std::to_string(variable));
        }
        assignment[static_cast<std::size_t>(variable - 1)] = value > 0;
    }
    return assignment;
}

bool satisfies(const Formula& formula, const std::vector<bool>& assignment) {
    for (const auto& clause : formula.clauses) {
        bool clause_satisfied = false;
        for (const int literal : clause) {
            const auto variable = static_cast<std::size_t>(
                (literal < 0 ? -static_cast<long long>(literal) : literal) - 1);
            const bool value = assignment[variable];
            if ((literal > 0 && value) || (literal < 0 && !value)) {
                clause_satisfied = true;
                break;
            }
        }
        if (!clause_satisfied) return false;
    }
    return true;
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "usage: imia-cnf-verify <formula.cnf> <sat-assignment.txt>\n";
        return 64;
    }
    try {
        const Formula formula = read_dimacs(argv[1]);
        const auto assignment = read_assignment(argv[2], formula.variables);
        if (!satisfies(formula, assignment)) {
            std::cerr << "FAIL: supplied assignment does not satisfy the CNF formula\n";
            return 1;
        }
        std::cout << "PASS: independently verified SAT assignment for "
                  << formula.variables << " variables and " << formula.clauses.size()
                  << " clauses\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "INVALID: " << error.what() << '\n';
        return 2;
    }
}
