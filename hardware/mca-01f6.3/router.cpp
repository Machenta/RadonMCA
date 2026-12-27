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
 static const set<string> wide={"PWR","PROT","RAW","VREF","MID","MID2","DUMP","VDD","0"};
 bool heavy=wide.count(names[n]);
 auto blocked=heavy?broad:occ;
 bool digital=names[n]=="MOSI"||names[n]=="SCK"||names[n]=="CS1"||names[n]=="CS2"||names[n]=="CLEAR";
 // Connect further loads to the existing SPI escape via on the bottom layer.
 static map<pair<int,int>,int> escape;
 bool bus=digital;
 int a0=a.id,b0=b.id;
 if(bus && escape.count({n,a0}))a.id=escape[{n,a0}];
 if(bus && escape.count({n,b0}))b.id=escape[{n,b0}];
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
   if(bus && v){
    if(i<L && b.id<L)escape.emplace(make_pair(n,b0),j);
    if(j<L && a.id<L)escape[{n,a0}]=i;
   }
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
  // Keep the shunt feed away from R11 and cross the AC path below both planes.
  if(j<L && names[n]=="MID" && abs(X(j)-338)<18 && abs(Y(j)-130)<14)continue;
  if(j<L && names[n]=="DIV" && abs(X(j)-380)<16 && abs(Y(j)-175)<9)continue;
  if(names[n]=="DIV" && ((abs(X(j)-338)<5 && abs(Y(j)-130)<9)||(abs(X(j)-380)<5 && abs(Y(j)-175)<9)||(abs(X(j)-385)<5 && abs(Y(j)-158)<9)))continue;
  if(names[n]=="DUMP" && Y(j)>108 && Y(j)<221 && X(j)>100 && X(j)<210)continue;
  if(names[n]=="DUMP" && Y(j)>132 && Y(j)<185 && j<L)continue;
  if((names[n]=="P1"||names[n]=="P2") && Y(j)>=139 && Y(j)<=190 &&
       (abs(X(j)-218)<16||abs(X(j)-313)<16))continue;
  if(digital && X(j)>330 && X(j)<426 && Y(j)<165)continue;
  if(digital && Y(j)<149 && X(j)>185 && X(j)<353)continue;
  if(digital && Y(j)<169 && X(j)>=234 && X(j)<=294)continue;
  // Keep the digital bus clear of both PGA analog pin banks.
  if(digital&&Y(j)>=125&&Y(j)<=195&&(abs(X(j)-275)<18||abs(X(j)-180)<18))continue;
  if(abs(d)==L){
   if(!via[i%L])push(j,-nd+230,i);
  }else push(j,-nd+delta(i,j)+(prevn[i]>=0&&i-prevn[i]!=d?24:0)+(digital?(j<L?65:0):(j>=L?45:0)),i);
 }
 }
 return false;
}
int main(){
 map<string,vector<Pad>> pads;
 string s;double x,y,w,h;int t,pairid; map<int, vector<int>> links;
 names.push_back("");
 while(cin>>s>>x>>y>>w>>h>>t>>pairid){
 if(!pads.count(s))names.push_back(s);
 int n=find(names.begin(),names.end(),s)-names.begin();
 for(int z=0;z<=t;z++)block(n,x*5,y*5,w*2.5,h*2.5,z,true);
 if(pairid){assert(s=="VDD");links[pairid].push_back(int(round(x*5)+W*round(y*5)));}
 pads[s].push_back({int(round(x*5)+W*round(y*5)),bool(t)});
 }
 int supply=find(names.begin(),names.end(),"VDD")-names.begin();
 for(auto &[key,ends]:links){
  assert(ends.size()==2);
  int from=ends[0], to=ends[1];
  cout<<"VDD 0 "<<X(from)*.2<<" "<<Y(from)*.2<<" "<<X(to)*.2<<" "<<Y(to)*.2<<"\n";
  for(int j=0;j<=40;j++)block(supply,X(from)+(X(to)-X(from))*j/40.,Y(from)+(Y(to)-Y(from))*j/40.,0,0,0,false,true);
 }
 vector<tuple<int,int,int,int>> edges;
 for(int n=1;n<int(names.size());n++){
 auto &p=pads[names[n]];
 if(names[n]=="hole"||plane(n))continue;
 for(int i=1;i<int(p.size());i++){
  int best=INT_MAX,u=0,v=0;
  for(int j=0;j<i;j++)for(int k=i;k<int(p.size());k++){
   int d=delta(p[j].id,p[k].id);if(d<best)best=d,u=j,v=k;
  }
  swap(p[v],p[i]);edges.emplace_back(best-((names[n]=="P1"||names[n]=="P2")?5000:names[n]=="MOSI"?1000:names[n]=="SCK"?1000:0),n,u,i);
 }
 }
 for(int n=1;n<int(names.size());n++)if(plane(n))
  for(auto p:pads[names[n]])if(!p.th&&!route(n,p,p)){cerr<<"no via "<<names[n]<<" "<<X(p.id)*.2<<" "<<Y(p.id)*.2<<endl;return 1;}
 sort(edges.begin(),edges.end());
 for(auto [d,n,u,v]:edges){
 auto &p=pads[names[n]];
 if(!route(n,p[u],p[v]))cerr<<"unrouted "<<names[n]<<" "<<X(p[u].id)*.2<<","<<Y(p[u].id)*.2<<" to "<<X(p[v].id)*.2<<","<<Y(p[v].id)*.2<<"\n";
 }
}
