#include <metal_stdlib>
using namespace metal;
constant float pi=3.14159265;
constant float tau=6.28318531;
struct Tune{
 float t,b,k,bass, vox,dr,mu,scene, u,grade,zoom,mode, hit,drive,amp,frame;
};
struct Color{float3 a,b;};
float2 turn(float2 p,float a){return float2(p.x*cos(a)-p.y*sin(a),p.y*cos(a)+p.x*sin(a));}
float h21(float2 p){
 float3 p3=fract(p.xyx*float3(.1031,.11369,.13787));
 p3+=dot(p3,p3.yzx+19.19);
 return fract((p3.x+p3.y)*p3.z);
}
float noise2(float2 x){
 float2 i=floor(x),f=fract(x);
 f=f*f*(3.-2.*f);
 return mix(mix(h21(i),h21(i+float2(1,0)),f.x),mix(h21(i+float2(0,1)),h21(i+1.),f.x),f.y);
}
float fb(float2 p){
 float x=.51*noise2(p);
 p=float2(p.x*1.65-p.y*1.25,p.x*1.25+p.y*1.65)+2.71;
 x+=.257*noise2(p);
 p=float2(p.x*1.65-p.y*1.25,p.x*1.25+p.y*1.65)+2.71;
 x+=.14*noise2(p);
 return x+.08*noise2(p*2.23);
}
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float x){return x*x;}
float p4(float x){return sq(sq(x));}
float p8(float x){return sq(p4(x));}
float line(float d,float w){return w*w/(w*w+d*d);}
float flare(float d,float w){return line(d,w)+.19*line(d,5.*w)+.045*line(d,20.*w);}
float grid(float x){return abs(fract(x+.5)-.5);}
float2 fold(float2 p,float count,float a){
 float arc=tau/count;
 float d=(fract((atan2(p.y,p.x)+a)/arc+.5)-.5)*arc;
 return length(p)*float2(cos(d),abs(sin(d)));
}
float stars(float2 p,float t,float n){
 float2 q=p*n, id=floor(q);
 float key=h21(id);
 float2 off=float2(fract(71.*key),fract(13.*key));
 float2 v=fract(q)-(.23+.54*off);
 float d=length(v), s=.006+.014*p8(key);
 float lum=sq(key)*sq(key)*(.7+.3*sin(171.*key+t*2.3));
 return (line(d,s)+.075*line(d,s*4.))*lum*smoothstep(.66,.97,key)*(1.-smoothstep(.10,.22,d));
}
float3 sky(float2 p,thread const Tune &f,Color c,bool under){
 float t=f.t;
 float2 norm=p;
 float x=p.x;
 float ht= (f.mode==3.? .201 : .184)+.014*sin(.37*t);
 float rad=.135+.018*f.k+.014*f.vox+.015*f.mu + (f.mode==4.? f.u*.09:0.);
 float2 q=float2(x,p.y-ht);float r=length(q);
 float a=atan2(q.y,q.x);
 float2 dir=q/max(.0001,r);
 float2 s=turn(dir,.09*t);
 float cloud=fb(float2(p.x*3.+.18*t,p.y*6.+.2*sin(p.x*5.-t*.3))+.24*fb(p*9.-t*.072));
 float3 back=mix(c.a,c.b,smoothstep(-.5,.5,x+.23*sin(.21*t)));
 float3 col=float3(.0015,.0025,.006)+back*(.025+.17*p4(cloud*1.25))*(.25+1.7*exp(-abs(p.y)*7.));
 col+=back*(.11*line(p.y,.063)+.09*line(q.y,.075))*(.25+.75*cloud);
 if(!under){
  col+=(stars(p+float2(t*.0011,0),t,43.)*.81+stars(turn(p,.006*t),t,91.)*.26)*float3(.73,.86,1.12);
 }
 float3 sun=mix(c.a,c.b,sat(.45-.46*dir.y+.23*sin(.41*t+dir.x*2.)));
 float z=r-rad;
 float wisps=fb(s*7.64+dir*1.54-r*7.+t*.17);
 float wind=noise2(s*75.+float2(.2*t,-r*12.));
 float corona=exp(-abs(z)*(28.-16.*wisps))*(.15+.8*wisps+.47*wind);
 float e=z-.009*(wisps-.5)-.003*(wind-.5);
 col+=sun*(corona*1.74+(.18+.67*wisps)*line(z,.046)+.25*line(z,.14));
 col+=sun*(.08+.18*wind)*line(r-rad*1.5,.15)*p4(1.-abs(dir.y)*.15);
 col=mix(col*.003+float3(.001,.001,.003)+sun*(.024*noise2(p*21.)+.025*line(e,.018)),col,smoothstep(-.0025,.001,z));
 col+=smoothstep(-.052,-.004,z)*sun*(flare(z,.0026)*3.5+flare(e,.0023)*2.4*(wisps+wind)+flare(e-.012*wind,.00087)*1.3);
 col+=float3(1.,.77,.64)*1.07*line(z,.0014);
 // atmosphere, occluding mountains and horizon
 float dx=x+.073*sin(.2*t);
 float mountains=(.01+.16*smoothstep(.09,.9,abs(dx)))*(.33+.86*fb(float2(dx*5.3,57.))+noise2(float2(dx*60.,11.))*.079);
 float mountain2=(.004+.137*smoothstep(.07,.86,abs(dx)))*(.1+.69*fb(float2(dx*7.1,8.))+.082*noise2(float2(dx*97.,8.)));
 if (p.y<mountains) col=back*(.035+.147*line(x,.32))*(1.+cloud*.56);
 if (p.y<mountain2) col=back*(.007+.029*line(x,.34));
 col+=back*(.08*flare(p.y,.005)+1.2*flare(p.y,.003)*line(x,.25));
 float portal=(f.mode==0.? .24 : .9);
 if (p.y>mountains){
  float rot=.09*t;
  float arc=grid((a+rot)*12./tau);
  float ring=flare(r-rad-.058,.00068)*smoothstep(.065,.099,arc)+.58*flare(r-rad-.07,.00068);
  ring+=flare(r-rad-.075,.0028)*line(grid((a-rot)*180./tau),.082);
  ring+=.6*flare(r-rad-.19,.00074)*line(grid((a+.046*t)*9./tau),.19);
  col+=mix(sun,float3(1.),.11)*ring*portal;
  float satellites=length(fold(q,6.,rot)-float2(rad+.058,0));
  col+=sun*portal*flare(satellites,.0036)*2.;
  if (f.mode==2. || f.mode==4.) {
   float2 uv=turn(q,-.27+.16*sin(t*.64));
   float ellipse=length(uv*float2(1.,7.55));
   float m=smoothstep(-.009,.009,uv.y);
   float ring2=flare(ellipse-.48,.007)*1.04+flare(ellipse-.41,.004)+.51*line(ellipse-.46,.053)*noise2(float2(ellipse*370.,t*.32));
   col+=c.b*ring2*(1.-m*(1.-smoothstep(rad-.002,rad+.003,r)));
  }
 }
 return col;
}
float3 ocean(float2 uv,thread const Tune &f,Color c){
 float2 p=uv/(f.zoom*(1.+.015*f.k));
 float t=f.t;
 p.y+=.105+.014*sin(t*.32);
 if(p.y>=0.)return sky(p,f,c,false);
 float h=-p.y;
 float z=.42/(h+.012);
 float2 sp=float2(z*p.x+t*.06,z*.92-t*.31);
 float vel=t*.48;
 float a=noise2(sp*float2(3.4,16.9)+vel);
 float w=fb(sp*float2(5.5,33.4)-vel+a*.65);
 float ripple=(a-.5)*.38+(w-.49)*1.52;
 float2 offset=float2((noise2(sp*float2(8.,44.)+t*.28)-.47)*.24,ripple*.5)*smoothstep(0.,.53,h);
 float3 refl=sky(float2(p.x,h)+offset,f,c,true);
 float3 tint=mix(c.a,c.b,sat(.5+p.x));
 float sheen=(.15+.85*p4(.76+w*.48))*line(p.x+offset.x,.165+.23*h);
 float3 sea=refl*(.36+.42*noise2(sp*float2(7.,40.))-min(.31,h*.55))+.018*tint;
 sea+=tint*(.045+.13*sheen)*p8(sat((w-.21)*1.82))*(.24+f.vox);
 return sea;
}
// Receding, separately articulated planes form a prismatic corridor
float3 corridor(float2 q,thread const Tune &f,Color c){
 float t=f.drive, mode=f.mode;
 q/=f.zoom*(1.+.048*f.k);
 float dolly=2.12*t+1.32*f.u*f.u+.22*f.bass;
 float2 offset=float2(.135*sin(t*.9),.102*cos(.91*t));
 float twist=t*.19+.22*sin(t*.73)+.073*f.k;
 if(mode==2.)twist=-twist;
 q=turn(q,twist);
 float3 col=float3(.0006,.001,.003);
 float3 farColor=mix(c.a,c.b,.5+.42*cos(t));
 float2 focus=q-offset;
 float rr=length(focus);
 float ang=atan2(focus.y,focus.x);
 float rays=sq(noise2(float2(ang*78.,t*.86)));
 col+=farColor*(.55*flare(rr,.026)+.14*line(rr,.19))*(.45+rays*3.);
 float sides=mode==0.?8.:mode==1.?6.:4.;
 float phase=fract(dolly);
 for(int j=12;j>=0;j--){
  float z=float(j)+1.-phase;
  float id=floor(dolly)+float(j);
  float2 p=focus*z+.32*offset+float2(.096*sin(id*.63),.064*cos(id*.59));
  float sp=.15*id+.37*sin(t*.76+id*.26);
  float2 v=fold(p,sides,sp);
  float radius=1.04+.048*sin(id*.84+t)+.047*f.k;
  float slope=tan(pi/sides);
  float l=v.x-radius;
  float d=abs(l);
  float motion=smoothstep(0.,.6,z)*(1.-smoothstep(7.,13.,z));
  float3 light=mix(c.a,c.b,.5+.485*sin(id*2.11+t*.4));
  float a=.0026+.00063*z;
  float trim=v.y/(slope*radius);
  float w= .84+.16*sin(t+id);
  float cut=smoothstep(.092,.096,grid(trim*2.5+.17));
  float slit=1.-smoothstep(.08,.095,abs(trim-.5));
  float area=(1.-smoothstep(.09,.094,d))*motion;
  col*=1.-area*.92;
  float lum=flare(l,a*1.26)*(.79+cut)*w;
  lum+=flare(l+.069,a*.54)*cut*.72+flare(l-.09,a*.61)*.38;
  lum+=line(d,.067)*(.02+.16*cut+.45*slit)*(.61+.4*cos(80.*d));
  lum+=flare(length(float2(trim-.5,l)),.02)*2.5;
  lum+=line(grid(trim*35.),.082)*line(l+.046,.008)*.91;
  lum+=flare(max(abs(l+.17)-.10,abs(trim-.99)-.007),.0022);
  lum*=1.-smoothstep(.42,.65,d);
  float3 spec=light*lum+.42*p8(line(l,a*.88))*(.4+.6*cut);
  float cdist=abs(v.x-slope*v.y*.4-1.4);
  if(mode!=0.)spec+=mix(c.a,c.b,1.-w)*flare(cdist,.009)*(.28+1.1*slit);
  col+=spec*motion*(1.15/(1.+.13*z));
 }
 float streak=grid(ang*(sides*7.)/tau+sin(t)*.42);
 float z0=1./max(.01,rr);
 float part=p8(.5+.5*cos(z0*3.2+dolly*2.6+floor(ang*13.)*4.));
 col+=farColor*line(streak,.022)*(.05+.4*part)*smoothstep(.06,.51,rr);
 return col;
}
float shape(float3 p,float t,float bass,float v,float mode){
 float r=length(p);
 float3 s=p/max(.02,r);
 s.xz=turn(s.xz,.56*t);s.yz=turn(s.yz,.41*t);
 float n=mode==1.?8.:mode==2.?5.:6.;
 float x=sin(n*s.x+.74*sin(5.*s.z+1.5*t))*cos(n*s.y-.61*t)+sin(n*s.z+.75*t)*cos(n*s.x-.76*t)+sin(n*s.y+.85*t)*cos(n*s.z+.84*t);
 float d=.064+.052*bass+.015*v;
 float3 ss=s*14.+x*1.4;
 float y=dot(sin(ss),cos(ss.yzx));
 if(mode==3.)x=abs(x)*1.15-.5;
 return r-.94-x*d-.023*y;
}
float3 chrome(float2 q,thread const Tune &f,Color c){
 float t=f.drive, mode=f.mode;
 q/=f.zoom*(1.+.062*f.k+.038*f.vox);
 q=turn(q,t*.182);
 float r=length(q);
 float a=atan2(q.y,q.x);
 float3 env=mix(c.a,c.b,.5+.5*cos(a+.3*t));
 float3 col=env*(.05+.78*line(r-.22,.07))*(.47+.34*noise2(q*7.8-t*.31));
 float flarelight=noise2(float2(a*82.,.56*t));
 col+=env*(.042+.31*flarelight)*line(r-.24,.125);
 // emissive gimbal
 for(int j=0;j<4;j++){
  float i=float(j);
  float2 w=turn(q,t*(.4+i*.04)+i*1.2);
  w.y*=1.+.5*i+ .42*sin(t+i);
  float ang=atan2(w.y,w.x);
  float dg=length(w)-.37-.055*i-.026*f.mu;
  float gate=grid(ang*(i+2.)/tau-.1*t);
  float3 tint=mix(c.a,c.b,i/3.);
  col+=tint*(flare(dg,.0015)*.82*smoothstep(.065,.08,gate)+.32*flare(dg-.006,.00084));
  col+=tint*flare(length(float2(gate,dg)),.008)*2.;
 }
 float3 ro=float3(0,0,3.6), rd=normalize(float3(q,-.804));
 float h=dot(ro,rd), disc=h*h-12.96+1.35*1.35;
 if(disc<0.)return col;
 float travel=-h-sqrt(disc);
 float3 p=ro+rd*travel;
 float dist=1.;
 for(int j=0;j<56;j++){
  dist=shape(p,t,f.bass,f.vox,mode);
  if(dist<.0017||travel>4.32)break;
  travel+=.409*dist;
  p=ro+rd*travel;
 }
 if(dist>.005)return col;
 float2 e=float2(.0023,0.);
 float3 n=normalize(float3(shape(p+e.xyy,t,f.bass,f.vox,mode),shape(p+e.yxy,t,f.bass,f.vox,mode),shape(p+e.yyx,t,f.bass,f.vox,mode))-dist);
 float3 ref=reflect(rd,n);
 ref.xy=turn(ref.xy,-t*.71);
 float fr=1.-sat(dot(-rd,n));
 float3 base=mix(c.a,c.b,smoothstep(-.65,.66,ref.x));
 float3 steel=float3(.004,.007,.013)+base*(.009+.099*sq(ref.y*.5+.5)+.09*fr);
 steel+=base*(2.4*line(ref.y+.36,.083)+.74*line(ref.y-.65,.10)+2.6*line(ref.y-.27,.024));
 steel+=float3(.92,.92,1.0)*(2.2*line(ref.y+.39,.019)+1.72*line(ref.y-.689,.027))*smoothstep(-.7,.26,ref.z);
 steel+=mix(c.b,c.a,sat(ref.z))*(1.8*line(ref.x-.34,.042)+1.4*line(ref.x+.82,.075))*sat(-ref.z);
 steel+=.79*base*line(ref.z+.36,.06);
 float crack=length(p)-(.97+.08*sin(2.44*t+.74));
 steel+=env*flare(crack,.0034)*(.64+f.vox*1.7);
 steel*=.33+.67*smoothstep(.72,1.03,length(p));
 return steel*.75+(base+.19)*p4(fr)*1.58;
}
// A cut-glass rosette, independent concentric crowns
float3 rosette(float2 q,thread const Tune &f,Color c){
 float t=f.drive;
 float m=f.mode;
 q/=f.zoom*(.97+.084*f.k);
 float a=atan2(q.y,q.x),r=length(q);
 float3 col=float3(.002,.001,.006);
 float n=m==0.?8.:m==1.?6.:m==2.?10.:5.;
 float2 coord=turn(q,.145*t);
 float wv=sin(.63*t);
 float h=.5+.5*cos(a*n+1.7*t);
 float3 tint=mix(c.b,c.a,h);
 float ax=grid((a+.145*t)*n/tau);
 col+=tint*(.037+.26*line(ax,.026))*(.21+.73*sq(noise2(float2(a*63.,t))));
 for(int j=0;j<6;j++){
  float i=float(j);
  float u=fract((i+.56*t)*.1666667);
  float size=.045*exp2(4.69*u);
  float fade=smoothstep(.0,.23,u)*(1.-smoothstep(.73,1.,u));
  float rot=.164*t+sin(t*.48+i*3.14159)*.24+u*.74;
  float2 g=fold(coord/size,n+(j%2==1?n:0.),rot);
  float x=g.x-.86;
  float y=g.y*n*.264;
  float d=abs(x)+y*(.45+.14*wv)-.41;
  float k=abs(x+.035)+y*(.66-.21*wv)-.265;
  float l=abs(x-.26)+y*.5-.13;
  float3 light=mix(c.a,c.b,(j%2==1?.92:.03)+.07*wv);
  float alpha=.0015/size+.0026;
  float gl=flare(d,alpha)+.56*flare(d-.061,alpha*.62)+.49*flare(k,alpha);
  float filigree=line(grid(d*28.),.11)*line(k,.043);
  float shine=(.5+.5*cos(x*26.+y*7.+2.*t));
  float facet=step(d,0.)*(.021+.39*p8(shine)+.21*filigree);
  float spot=flare(length(float2(x-.28,y)),.029);
  col*=1.-.89*fade*step(d,0.);
  col+=fade*(light*(1.04*gl+facet+2.2*spot+.74*flare(l,alpha))+p4(line(d,alpha))*.42);
 }
 col+=mix(c.b,c.a,.5)*(1.45*flare(r,.025)+.15*line(r,.17))*(1.+f.vox);
 float eye=.041+.024*f.vox+.021*f.k;
 col*=.038+.96*smoothstep(eye-.003,eye+.005,r);
 col+=c.b*flare(r-eye,.0015)*1.9;
 float wave=fract(f.b*.5);
 float spokes=line(grid(a*n/tau+t*.16),.074);
 col+=tint*flare(r-.08-.72*wave,.00265)*(1.-wave)*(.35+spokes*1.58);
 return col;
}
// A flowing toroidal field with multiple filaments
float3 plasma(float2 q,thread const Tune &f,Color c){
 float t=f.drive, m=f.mode;
 q/=f.zoom*(.97+.067*f.k);
 q=turn(q,.29*t);
 float r=length(q),a=atan2(q.y,q.x);
 float3 col=float3(.0018,.001,.006);
 float n=3.+m;
 float s=sin(a*n+t*1.28);
 float d=.228+.038*sin(a*n+.7*t)+.019*sin(8.*a-1.27*t);
 float3 back=mix(c.a,c.b,.5+.5*s);
 col+=back*(.098*line(r-d,.162)+.036*noise2(q*6.4-t*.46));
 for(int j=0;j<32;j++){
  float i=float(j)/31.;
  float phase=a*n+.85*t+i*3.6;
  float wav=sin(phase+.63*cos(3.*a-1.4*t+i*4.));
  float x=.183+.129*i+(.078+.038*f.vox)*wav+.037*sin(1.4*t-a*7.+i*4.)+.026*cos(8.*a+.75*t+i*8.3);
  float w=.00074+.0008*sq(sin(phase-i*3.));
  float3 light=mix(c.a,c.b,.5+.47*cos(a*2.+i*3.8+t*.65));
  float line1=flare(r-x,w)*(.19+.43*p4(.5+.5*sin(phase)));
  float line2=flare(r-x*1.75,.0011)*(.037+.21*p8(.5+.5*cos(phase*2.)));
  float spark=flare(length(float2((r-x),grid((a+.38*t+i*.52)*5./tau))),.005)*2.54;
  col+=light*(line1+line2+spark)*(.65+.55*f.mu);
 }
 float ray=line(grid(a*43./tau+.065*t),.018);
 col+=back*.18*ray*line(r-d,.23);
 col+=back*(.37+.39*f.vox)*flare(r-.076-.017*f.vox,.0017);
 col+=back*.16*line(r-.071,.031);
 return col;
}
// A procession of mirrored obsidian gates above the water
float3 causeway(float2 q,thread const Tune &f,Color c){
 float t=f.drive;
 float yrot=.018*sin(.61*t);
 float2 p=turn(q,yrot);
 float3 col=ocean(p,f,c);
 float h= .105+.014*sin(f.t*.32);
 float2 w=p/(f.zoom*(1.+.015*f.k));
 w.y+=h;
 float wet=smoothstep(.001,.021,-w.y);
 w.x+=wet*(noise2(float2(w.x*31.,w.y*290.+f.t*1.4))-.5)*(.014+.058*abs(w.y));
 float side=sign(w.x);
 float yy=abs(w.y)+wet*.021*(noise2(w*217.+t)-.5);
 float x=abs(w.x);
 float motion=t*(f.mode==1.?2.76:1.58)+f.u*.99;
 for(int j=9;j>=0;j--){
  float z=float(j)+1.-fract(motion);
  float id=floor(motion)+float(j);
  float2 coord=float2(x,yy)*z;
  float wobble=sin(id*.83+1.51*t);
  float amp=1.24+.48*wobble+.14*side*sin(.82*id+1.1*t)+.47*f.vox+.12*f.k;
  float dx=coord.x-1.76-.157*coord.y;
  float front=abs(dx)-.115;
  float dy=coord.y-amp;
  float k=abs(dx+.031)-.014;
  float d=max(front,dy+.79*dx);
  float back=max(abs(dx+.156)-.063,dy+.162+dx*.75);
  float3 light=mix(c.a,c.b,smoothstep(-.20,.20,w.x));
  float width=.003+.0011*z;
  float alpha=(1.-smoothstep(6.5,10.,z))*smoothstep(.06,.61,z);
  float fog=alpha*(1.-wet*.42);
  float v=1.-smoothstep(-.001,.002,min(d,back));
  col=mix(col,float3(.001,.002,.007)+light*(.009+.053*max(.0,dx*5.)+.055*line(d,.042)),v*fog);
  float gl=flare(d,width)*.41+flare(back,width*.75)*.23;
  gl+=flare(k,width*.85)*(1.-smoothstep(-.16,-.15,dy))*(.17+.73*line(dy+.38,.135));
  gl+=flare(length(float2(dx+.1,dy-.08)),.022)*3.;
  gl+=flare(dx+.10,width*1.8)*(1.-smoothstep(0.,.09,dy))*.97;
  gl+=line(grid(coord.y*13.),.086)*line(dx-.045,.02)*.85*step(dy+.11,0.);
  gl+=.79*flare(coord.y-.006,width*1.23)*line(dx,.28);
  gl+=p4(line(dx+.107,.15))*(.32+.23*f.dr)*line(dy,.56);
  col+=light*(gl*fog);
 }
 return col;
}
kernel void world(device uchar4 *out [[buffer(0)]],constant Tune &tune [[buffer(1)]],uint2 id [[thread_position_in_grid]],uint2 wh [[threads_per_grid]]){
 Tune f=tune;
 float2 uv=(float2(id)+.5-.5*float2(wh))/float(wh.y);
 uv.y=-uv.y;
 Color c;
 switch(int(f.grade)){
 case 0:c={float3(.022,.21,1.),float3(.15,.94,1.)};break;
 case 1:c={float3(1.,.073,.008),float3(1.,.62,.096)};break;
 case 2:c={float3(.008,.45,1.),float3(1.,.086,.017)};break;
 case 3:c={float3(.38,.031,1.),float3(.005,.89,1.)};break;
 default:c={float3(1.,.02,.19),float3(1.,.48,.048)};break;
 }
 float2 z=uv/(1.+.048*f.hit);
 float3 col;
 switch(int(f.scene)){
 case 0:col=ocean(z,f,c);break;
 case 1:col=corridor(z,f,c);break; case 2:col=chrome(z,f,c);break;case 3:col=rosette(z,f,c);break;case 5:col=causeway(z,f,c)*.72;break;default:col=plasma(z,f,c);break;
 }
 float t=f.t;
 float2 fog=turn(uv,t*.037)+float2(.003*t,.014*t);
 float motes=stars(fog,t,21.)+.21*stars(fog*1.43-t*.014,t,38.);
 col+=(.56+.4*f.dr)*motes*(c.b+.38);
 col+=.008*float3(.07,.12,.23);
 col*=1.07-.66*dot(uv,uv);
 col+=f.hit*(.08*c.b+.035)*line(length(uv),.46);
 col*=1.06+.15*f.k+.16*f.mu;
 if(f.scene>0.&&f.scene<5.){
  float exposure=f.scene==1.?.58:f.scene==3.?.55:f.scene==4.?.51:.89;
  col*=exposure;
  col=pow(max(col,float3(.00001)),float3(1.11));
 }
 col=max(col,0.);
 float3 rgb=saturate((col*(2.51*col+.03))/(col*(2.43*col+.59)+.14));
 rgb=pow(rgb,float3(.47))*f.amp;
 rgb+=.015*(h21(float2(id)+float2(f.frame*3.1,306.))-.5);
 out[id.y*wh.x+id.x]=uchar4(uchar3(255.*saturate(rgb.bgr)),255);
}
