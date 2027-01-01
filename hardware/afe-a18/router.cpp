// Outer-layer grid router. Connect nearest pad pairs per net, avoiding pad vias.
#include <bits/stdc++.h>
using namespace std;
constexpr int W=490,H=380,L=W*H,N=2*L;
int broad[N],occ[N],via[L],distn[N],prevn[N];
int X(int i){return i%W;}
int Y(int i){return i%L/W;}
int delta(int i,int j){int x=abs(X(i)-X(j)),y=abs(Y(i)-Y(j));return max(x,y)*10+min(x,y)*4;}
void mark(int &a,int n){a=(!a||a==n)?n:-1;}
void block(int net,double x,double y,double w,double h,int layer,bool pad,bool heavy=false){
 for(int i=max(0,int(x-w-6));i<=min(W-1,int(x+w+6));i++)
 for(int j=max(0,int(y-h-6));j<=min(H-1,int(y+h+6));j++){
  double r=hypot(max(0.,abs(i-x)-w),max(0.,abs(j-y)-h));
  int p=j*W+i;
  if(r<(pad?2.36:heavy?3.7:3.05))mark(broad[p+layer*L],net);
  if(r<(pad?1.8:heavy?3.05:2.45))mark(occ[p+layer*L],net);
  if(r<(pad?3.15:heavy?4.3:3.65))mark(via[p],pad?-1:net);
 }
}
struct Pad{int id;bool th;};
vector<string>names;
bool plane(int n){return names[n]=="0"||names[n]=="VDD";}
bool route(int n,Pad a,Pad b){
 static const set<string> wide={"VIN","VDD","0"};
 bool heavy=wide.count(names[n]);
 auto blocked=heavy?broad:occ;
 bool digital=names[n]=="MOSI"||names[n]=="SCK"||names[n]=="CS1"||names[n]=="CS2"||names[n]=="CLEAR";
 fill_n(distn,N,INT_MAX);
 priority_queue<tuple<int,int,int>>q;
 auto push=[&](int i,int d,int j){
 if(d>=distn[i])return;
 distn[i]=d;prevn[i]=j;q.emplace(-d-delta(i,b.id),-d,i);};
 push(a.id,0,-1);if(a.th)push(a.id+L,0,-1);
 while(!q.empty()){
 auto [score,nd,i]=q.top();q.pop();if(-nd!=distn[i])continue;
 if(plane(n) ? i>=L : (i==b.id||(b.th&&i==b.id+L))){
  int start=i;
  while(i!=-1){
   int j=prevn[i];
   block(n,X(i),Y(i),0,0,i/L,false,heavy);
   if(j<0)break;
   bool v=abs(i-j)==L;
   if(v)for(int z:{0,1})block(n,X(i),Y(i),1.75,1.75,z,true);
   if(v||prevn[j]<0||j-prevn[j]!=i-j){
    cout<<names[n]<<' '<<(v?2:i/L)<<' '<<X(start)*.2<<' '<<Y(start)*.2<<' '<<X(j)*.2<<' '<<Y(j)*.2<<'\n';
    start=j;
   }
   i=j;
  }
  return true;
 }
 for(int d:{1,-1,W,-W,W-1,W+1,-W+1,-W-1,i<L?L:-L}){
  int j=i+d;
  if(X(j)<5||X(j)>W-5||Y(j)<5||Y(j)>H-5||(blocked[j]&&blocked[j]!=n))continue;
  if(abs(d)==L){
   if(!via[i%L])push(j,-nd+230,i);
  }else push(j,-nd+delta(i,j)+(prevn[i]>=0&&i-prevn[i]!=d?24:0)+(digital?(j<L?35:0):(j>=L?45:0)),i);
 }
 }
 return false;
}
int main(){
 map<string,vector<Pad>> pads;
 string s;double x,y,w,h;int t;
 names.push_back("");
 while(cin>>s>>x>>y>>w>>h>>t){
 if(!pads.count(s))names.push_back(s);
 int n=find(names.begin(),names.end(),s)-names.begin();
 for(int z=0;z<=t;z++)block(n,x*5,y*5,w*2.5,h*2.5,z,true);
 pads[s].push_back({int(round(x*5)+W*round(y*5)),bool(t)});
 }
 // Local VDD bridges between SOIC pin 8 and the 100 nF pad.
 int vdd=find(names.begin(),names.end(),"VDD")-names.begin();
 for(int x:{212,357}){
   for(int j=x;j<=x+12;j++)block(vdd,j,150,0,0,0,false,true);
   cout<<"VDD 0 "<<x*.2<<" 30 "<<(x+12)*.2<<" 30\n";
 }
 // Keep SUM away from R8 output pad to reduce stray feedback.
 for(int x=163;x<=173;x++)for(int y=161;y<=165;y++)occ[x+y*W]=-1;
 vector<tuple<int,int,int,int>> edges;
 for(int n=1;n<int(names.size());n++){
 auto &p=pads[names[n]];
 if(names[n]=="hole"||plane(n))continue;
 for(int i=1;i<int(p.size());i++){
  int best=INT_MAX,u=0,v=0;
  for(int j=0;j<i;j++)for(int k=i;k<int(p.size());k++){
   int d=delta(p[j].id,p[k].id);if(d<best)best=d,u=j,v=k;
  }
  swap(p[v],p[i]);edges.emplace_back(best-((names[n]=="SUM"||names[n]=="ANODE")?5000:0),n,u,i);
 }
 }
 for(int n=1;n<int(names.size());n++)if(plane(n))
  for(auto p:pads[names[n]])if(!p.th&&!route(n,p,p)){cerr<<names[n]<<" "<<X(p.id)<<" "<<Y(p.id)<<endl;return 1;}
 sort(edges.begin(),edges.end());
 for(auto [d,n,u,v]:edges){
 auto &p=pads[names[n]];
 if(!route(n,p[u],p[v]))cerr<<"unrouted "<<names[n]<<" "<<X(p[u].id)*.2<<","<<Y(p[u].id)*.2<<" to "<<X(p[v].id)*.2<<","<<Y(p[v].id)*.2<<"\n";
 }
}
