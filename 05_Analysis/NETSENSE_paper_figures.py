"""Recreate NETSENSE v1.3 paper figure PNGs using the original full trials.csv.
Run: python NETSENSE_paper_figures.py --input path/to/trials.csv --output paper_figures
Requires matplotlib, pandas, numpy. Figures 1-4 are explanatory diagrams;
figures 5-9 are recalculated from completed full experiment data.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.patches import Patch
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',required=True,help='Original full trials.csv')
parser.add_argument('--output',default='paper_figures')
args=parser.parse_args()

# New print-ready charts; all values computed directly from the saved full experiment.
chart_dir=Path(args.output);chart_dir.mkdir(parents=True,exist_ok=True)
trials=pd.read_csv(args.input)
assert len(trials)==60 and trials.groupby(['policy','loss_percent']).size().eq(10).all()
assert trials.false_alarms.sum()==159 and trials.fault_status.eq('DETECTED').sum()==58
g=trials.groupby(['policy','loss_percent'])
loss=[0,5,10]; x=np.arange(3)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.labelsize':8.5,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':.6,'axes.spines.top':False,'axes.spines.right':False,'hatch.linewidth':.65,'figure.facecolor':'white','savefig.facecolor':'white','axes.axisbelow':True})
def figax():
    fig,ax=plt.subplots(figsize=(3.1,1.98))
    fig.subplots_adjust(left=.19,right=.98,bottom=.20,top=.84)
    ax.grid(axis='y',color='#d0d0d0',linewidth=.5)
    ax.tick_params(length=3,width=.6)
    return fig,ax
def finish(fig,ax,num,ylabel,ylim=None,legend=True,xlabel=True):
    ax.set_ylabel(ylabel,labelpad=4)
    if ylim: ax.set_ylim(*ylim)
    if xlabel:
        ax.set_xticks(x,['0','5','10']); ax.set_xlabel('Packet loss (%)',labelpad=3)
    if legend:
        ax.legend(loc='lower center',bbox_to_anchor=(.5,1.015),ncol=2,frameon=False,handlelength=1.5,columnspacing=1.3,borderaxespad=0)
    fig.savefig(chart_dir/f'fig{num}.png',dpi=400)
    plt.close(fig)
def bars(num,col,ylabel,ylim):
    fig,ax=figax()
    for k,p in enumerate('AB'):
        means=g[col].mean().loc[p].reindex(loss).values
        sds=g[col].std().loc[p].reindex(loss).values
        pos=x+(-.19 if k==0 else .19)
        bars=ax.bar(pos,means,.34,yerr=sds,label=f'Policy {p}',color='#252525' if k==0 else '#fff',edgecolor='#202020',hatch='' if k==0 else '///',linewidth=.8,error_kw={'elinewidth':.8,'capsize':2.2,'capthick':.8,'ecolor':'#555'})
        for j,(m,s) in enumerate(zip(means,sds)):
            if num==5:
                ax.text(pos[j],max(.12,m+s+.13),f'{m:.1f}',ha='center',va='bottom',fontsize=7.2)
    finish(fig,ax,num,ylabel,ylim)
bars(5,'false_alarms','False alarms / trial',(0,15))
bars(6,'detection_time_s','Detection time (s)',(0,4.1))
fig,ax=figax()
for k,p in enumerate('AB'):
    pos=x+(-.19 if k==0 else .19)
    rows=[g.get_group((p,l)).detection_time_s.dropna().values for l in loss]
    b=ax.boxplot(rows,positions=pos,widths=.28,patch_artist=True,showfliers=False,manage_ticks=False,
      boxprops={'facecolor':'#777' if k==0 else 'white','edgecolor':'#333','linewidth':.7},
      whiskerprops={'linewidth':.7,'color':'#333'},capprops={'linewidth':.7,'color':'#333'},medianprops={'color':'black','linewidth':1})
    for vals,pp in zip(rows,pos):
        jitter=np.linspace(-.07,.07,len(vals))
        ax.scatter(pp+jitter,vals,s=8,facecolors='#202020' if k==0 else 'white',edgecolors='#333',linewidths=.5,zorder=4)
handles=[Patch(facecolor='#777',edgecolor='#333',label='Policy A'),Patch(facecolor='white',edgecolor='#333',label='Policy B')]
ax.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False,handlelength=1.5,borderaxespad=0)
finish(fig,ax,7,'Detection time (s)',(0,4.1),legend=False)
fig,ax=figax()
for k,p in enumerate('AB'):
    rates=(g.normal_failures.sum()/g.normal_checks.sum()*100).loc[p].reindex(loss).values
    ax.plot(x,rates,label=f'Policy {p}',color='#222' if k==0 else '#666',marker='o' if k==0 else 's',markersize=4,linestyle='-' if k==0 else '--',linewidth=1.2,markerfacecolor='#222' if k==0 else 'white',markeredgewidth=.8)
finish(fig,ax,8,'HTTP failure rate (%)',(0,12.5))
fig,ax=plt.subplots(figsize=(3.1,1.80));fig.subplots_adjust(left=.25,right=.98,bottom=.23,top=.81)
groups=[(p,l) for l in loss for p in 'AB'];y=np.arange(6)
det=np.array([g.get_group(v).fault_status.eq('DETECTED').sum() for v in groups])
already=np.array([g.get_group(v).fault_status.eq('ALREADY_DOWN').sum() for v in groups])
ax.barh(y,det,height=.62,color='#555',edgecolor='#333',linewidth=.6,label='Detected')
ax.barh(y,already,left=det,height=.62,color='white',hatch='///',edgecolor='#333',linewidth=.6,label='Already down')
for i,(n,a) in enumerate(zip(det,already)):
    ax.text(n-.20,i,str(n),va='center',ha='right',color='white',fontsize=7.5)
    if a:ax.text(n+.5,i,str(a),va='center',ha='center',fontsize=7)
ax.set_yticks(y,[f'{p} / {l}%' for p,l in groups]); ax.invert_yaxis(); ax.set_xlim(0,10);ax.set_xticks([0,2,4,6,8,10]);ax.set_xlabel('Trials');ax.legend(loc='lower center',bbox_to_anchor=(.45,1.02),ncol=2,frameon=False,handlelength=1.4,columnspacing=.8,borderaxespad=0);ax.grid(axis='x',color='#d0d0d0',linewidth=.5)
fig.savefig(chart_dir/'fig9.png',dpi=400);plt.close(fig)


from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Polygon
P=chart_dir
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.4,'figure.facecolor':'white','savefig.facecolor':'white'})
def setup(w,h):
    f=plt.figure(figsize=(w/2.54,h/2.54));a=f.add_axes([0,0,1,1]);a.set(xlim=(0,1),ylim=(0,1));a.axis('off');return f,a
def box(a,x,y,w,h,txt,fs=8,fc='white',weight='normal'):
    a.add_patch(Rectangle((x-w/2,y-h/2),w,h,facecolor=fc,edgecolor='#333',lw=.75))
    a.text(x,y,txt,ha='center',va='center',fontsize=fs,fontweight=weight,linespacing=1.15)
def arr(a,x1,y1,x2,y2):
    a.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle='-|>',mutation_scale=7,lw=.75,color='#333',shrinkA=0,shrinkB=0))
def save(f,n):
    f.savefig(P/f'diagram{n}.png',dpi=420);plt.close(f)
# Policy example: check events and resulting service state directly aligned.
f,a=setup(6.65,4.5)
for y,label,times,outcomes,states in [(.78,'A: 1 s / 3 consecutive failures',['0 s','1 s','2 s','3 s'],['S','F','F','F'],['UP','UP','UP','DOWN']),(.40,'B: 3 s / 1 failure',['0 s','3 s','6 s'],['S','F','S'],['UP','DOWN','UP'])]:
    a.text(.02,y+.15,label,ha='left',fontsize=8.0,fontweight='bold')
    xs=[.14,.37,.60,.83] if len(times)==4 else [.14,.49,.84]
    a.plot([xs[0],xs[-1]],[y,y],color='#777',lw=.8,zorder=0)
    for xx,tt,ooo,st in zip(xs,times,outcomes,states):
        a.text(xx,y+.07,tt,ha='center',va='bottom',fontsize=7.5)
        box(a,xx,y,.105,.12,ooo,7.5,'#ddd' if ooo=='F' else 'white')
        a.text(xx,y-.085,st,ha='center',va='top',fontsize=7.5,fontweight='bold' if st=='DOWN' else 'normal')
a.text(.02,.22,'S: success; F: failure. Example only.\nDOWN after failed check completes;\none success restores UP in both policies.',ha='left',va='top',fontsize=7.3)
save(f,1)
# Network: vertical request path, return path, shared namespace host.
f,a=setup(8.65,5.1)
a.add_patch(Rectangle((.025,.025),.95,.95,fill=False,lw=.8,ls='--',edgecolor='#777'))
a.text(.5,.93,'NETSENSE-LAB (Ubuntu 22.04.5 LTS, 2 vCPU, 2 GB)',ha='center',va='center',fontsize=7.4)
box(a,.35,.75,.57,.21,'ns-monitor / experiment.py\nveth-mon  10.200.0.1/24',8)
box(a,.35,.47,.57,.17,'tc netem (veth-mon egress)\nRandom loss: 0%, 5%, 10%',8,'#f0f0f0')
box(a,.35,.18,.57,.22,'ns-server / health_server.py\nveth-srv  10.200.0.2/24\nTCP 8080 /health',7.8)
arr(a,.35,.645,.35,.555);arr(a,.35,.385,.35,.29)
a.text(.39,.598,'Request',ha='left',va='center',fontsize=7)
a.text(.39,.337,'Request',ha='left',va='center',fontsize=7)
a.plot([.635,.88,.88],[.18,.18,.75],color='#333',lw=.75);arr(a,.88,.75,.635,.75)
a.text(.76,.465,'Return\nNo loss\nconfigured',fontsize=7.2,ha='center',va='center')
save(f,2)
# Trial sequence with compact branch.
f,a=setup(5.95,7.0)
seq=[(.91,'Initialize trial\nLoss 0%; start and verify server'),(.75,'Apply policy and loss condition\nA/B; 0%, 5%, or 10%'),(.59,'Normal observation (300 s)\nCount UP → DOWN transitions'),(.43,'Terminate server; confirm stop\nRecord fault time')]
for i,(y,label) in enumerate(seq):
    box(a,.5,y,.94,.115,label,7.8)
    if i<3:arr(a,.5,y-.0575,.5,seq[i+1][0]+.0575)
arr(a,.5,.3725,.5,.33)
a.add_patch(Polygon([[.5,.33],[.87,.25],[.5,.17],[.13,.25]],closed=True,fc='white',ec='#333',lw=.75))
a.text(.5,.25,'Already DOWN?',ha='center',va='center',fontsize=7.4)
# result labels branch, next trial is in body.
arr(a,.24,.226,.24,.1495)
arr(a,.76,.226,.76,.1495)
a.text(.21,.19,'Yes',ha='right',fontsize=7);a.text(.79,.19,'No',ha='left',fontsize=7)
box(a,.24,.102,.43,.095,'ALREADY_DOWN\nTime missing',6.8)
box(a,.76,.102,.43,.095,'Keep checking\nDetect / time out',7.0)
a.text(.5,.001,'Save records; proceed to next trial',ha='center',va='bottom',fontsize=7.0)
save(f,3)
# Pipeline stages, identical small text footprint.
f,a=setup(5.95,6.6)
nodes=[('Raw data','checks.csv, trials.csv, metadata.json'),('Validate','validate_data.py; checks and hashes'),('Analyze','analyze_data.py; summary and drift'),('Evaluate hypothesis','evaluate_hypothesis.py; verdict'),('Visualize','plot_results.py; PNG and SVG')]
for i,(title,sub) in enumerate(nodes):
    y=.91-i*.205
    box(a,.5,y,.96,.15,'',8,'#f5f5f5' if i==0 else 'white')
    a.text(.5,y+.024,title,ha='center',va='center',fontsize=8.4,fontweight='bold')
    a.text(.5,y-.036,sub,ha='center',va='center',fontsize=7.3)
    if i<4:arr(a,.5,y-.075,.5,y-.13)
save(f,4)
