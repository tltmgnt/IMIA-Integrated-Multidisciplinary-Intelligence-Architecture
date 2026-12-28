// Independent C++17 DRAT checker; separate implementation from the Rust checker.
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
namespace {
using Lit=std::int64_t; using Clause=std::vector<Lit>; using DB=std::vector<Clause>;
struct Formula { std::size_t vars=0; DB clauses; };
Lit number(const std::string& s,const std::string& where) {
 std::size_t n=0; long long v=0;
 try { v=std::stoll(s,&n,10); } catch(...) { throw std::runtime_error(where+": invalid integer '"+s+"'"); }
 if(n!=s.size()) throw std::runtime_error(where+": invalid integer '"+s+"'");
 return static_cast<Lit>(v);
}
bool tautology(const Clause& c) {
 for(Lit x:c) if(std::find(c.begin(),c.end(),-x)!=c.end()) return true;
 return false;
}
void validate(const Clause& c,std::size_t vars,const std::string& where) {
 for(std::size_t i=0;i<c.size();++i) {
  Lit x=c[i]; if(x==std::numeric_limits<Lit>::min()) throw std::runtime_error(where+": literal overflow");
  auto v=static_cast<std::uint64_t>(x<0?-x:x);
  if(v==0||v>vars) throw std::runtime_error(where+": literal outside variable range");
  if(std::find(c.begin(),c.begin()+static_cast<std::ptrdiff_t>(i),x)!=c.begin()+static_cast<std::ptrdiff_t>(i))
   throw std::runtime_error(where+": duplicate literal");
  if(std::find(c.begin(),c.begin()+static_cast<std::ptrdiff_t>(i),-x)!=c.begin()+static_cast<std::ptrdiff_t>(i))
   throw std::runtime_error(where+": tautological clause");
 }
}
Formula dimacs(const std::string& path) {
 std::ifstream in(path); if(!in) throw std::runtime_error("cannot open DIMACS: "+path);
 Formula f; bool header=false; std::size_t expected=0; Clause current; std::string line; std::size_t ln=0;
 while(std::getline(in,line)) {
  ++ln; std::istringstream row(line); std::string t; if(!(row>>t)) continue; if(t=="c") continue;
  if(t=="p") {
   if(header||!f.clauses.empty()||!current.empty()) throw std::runtime_error("misplaced DIMACS header");
   std::string kind,vs,cs,extra;
   if(!(row>>kind>>vs>>cs)||(row>>extra)||kind!="cnf") throw std::runtime_error("expected p cnf <vars> <clauses>");
   Lit v=number(vs,"variable count"), c=number(cs,"clause count");
   if(v<0||c<0||v>std::numeric_limits<int>::max()) throw std::runtime_error("DIMACS count out of range");
   f.vars=static_cast<std::size_t>(v); expected=static_cast<std::size_t>(c); header=true; continue;
  }
  if(!header) throw std::runtime_error("clause before DIMACS header");
  do { Lit x=number(t,"DIMACS line "+std::to_string(ln)); if(x==0) {
    validate(current,f.vars,"DIMACS clause"); f.clauses.push_back(current); current.clear();
    if(f.clauses.size()>expected) throw std::runtime_error("too many DIMACS clauses");
   } else current.push_back(x);
  } while(row>>t);
 }
 if(!header) throw std::runtime_error("missing DIMACS header");
 if(!current.empty()) throw std::runtime_error("unterminated DIMACS clause");
 if(f.clauses.size()!=expected) throw std::runtime_error("DIMACS clause count mismatch");
 return f;
}
bool conflict(const DB& db,const Clause& assumptions,std::size_t vars) {
 std::vector<std::int8_t> val(vars+1,0);
 for(Lit x:assumptions) { auto v=static_cast<std::size_t>(x<0?-x:x); if(v==0||v>vars)return false;
  std::int8_t sign=x>0?1:-1; if(val[v]==-sign)return true; val[v]=sign; }
 for(;;) { bool changed=false;
  for(const auto& c:db) { bool sat=false; std::size_t free=0; Lit last=0;
   for(Lit x:c) { auto v=static_cast<std::size_t>(x<0?-x:x); auto a=val[v];
    if(a!=0&&((x>0&&a==1)||(x<0&&a==-1))) {sat=true;break;}
    if(a==0){++free;last=x;}
   }
   if (sat) continue;
   if (free == 0) return true;
   if(free==1){auto v=static_cast<std::size_t>(last<0?-last:last);std::int8_t s=last>0?1:-1;
    if (val[v] == -s) return true;
    if (val[v] == 0) { val[v] = s; changed = true; }
   }
  }
  if(!changed)return false;
 }
}
bool rup(const DB& db,const Clause& c,std::size_t vars) { Clause a; for(Lit x:c)a.push_back(-x); return conflict(db,a,vars); }
bool rat(const DB& db,const Clause& c,std::size_t vars) {
 if (c.empty()) return rup(db, c, vars);
 Lit pivot = c.front();
 for(const auto& other:db) {
  if(std::find(other.begin(),other.end(),-pivot)==other.end())continue;
  Clause r; for(Lit x:c)if(x!=pivot)r.push_back(x); for(Lit x:other)if(x!=-pivot)r.push_back(x);
  if(!tautology(r)&&!rup(db,r,vars))return false;
 } return true;
}
bool same(const Clause& a,const Clause& b) { if(a.size()!=b.size())return false; Clause x=a,y=b;std::sort(x.begin(),x.end());std::sort(y.begin(),y.end());return x==y; }
struct Token {std::string value;std::size_t line;};
std::vector<Token> proof(const std::string& path) {
 std::ifstream in(path);if(!in)throw std::runtime_error("cannot open proof: "+path);
 std::vector<Token> out;std::string line;std::size_t ln=0;
 while(std::getline(in,line)){++ln;std::istringstream row(line);std::string t;if(!(row>>t))continue;if(t=="c")continue;do{out.push_back({t,ln});}while(row>>t);}
 return out;
}
void verify(const Formula& f,const std::vector<Token>& ts) {
 DB db=f.clauses;std::size_t i=0,adds=0,dels=0,ignored=0;bool empty=false;
 while(i<ts.size()&&!empty) {
  std::size_t ln=ts[i].line;bool del=ts[i].value=="d";if(del){++i;if(i==ts.size())throw std::runtime_error("deletion missing zero");}
  Clause c;bool ended=false;
  while(i<ts.size()){Token t=ts[i++];Lit x=number(t.value,"proof line "+std::to_string(t.line));if(x==0){ended=true;break;}
   if(x==std::numeric_limits<Lit>::min())throw std::runtime_error("proof literal overflow");
   auto v=static_cast<std::uint64_t>(x<0?-x:x);if(v==0||v>f.vars)throw std::runtime_error("proof literal out of range");c.push_back(x);
  }
  if(!ended)throw std::runtime_error("proof record missing zero at line "+std::to_string(ln));
  validate(c,f.vars,"proof clause");
  if(del){auto it=std::find_if(db.begin(),db.end(),[&](const Clause& old){return same(old,c);});if(it==db.end())++ignored;else{db.erase(it);++dels;}}
  else {if(!rup(db,c,f.vars)&&!rat(db,c,f.vars))throw std::runtime_error("addition neither RUP nor RAT at line "+std::to_string(ln));empty=c.empty();db.push_back(c);++adds;}
 }
 if(!empty)throw std::runtime_error("proof did not derive empty clause");
 std::cout<<"VERIFIED_UNSAT additions="<<adds<<" deletions="<<dels<<" ignored_deletions="<<ignored<<"\n";
}
}
int main(int argc,char** argv) {
 if(argc!=3){std::cerr<<"usage: imia-cnf-verify-drat <formula.cnf> <proof.drat>\n";return 64;}
 try{verify(dimacs(argv[1]),proof(argv[2]));return 0;}catch(const std::exception& e){std::cerr<<"REJECTED: "<<e.what()<<"\n";return 1;}
}