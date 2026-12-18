#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
static FILE *out;
static void emit(const unsigned char *p,size_t n) {
 for (size_t i=0;i<n;i++) fprintf(out,"%02x",p[i]);
}
static void start(const char *tag,const char *p){
 if (!out) {
  const char *n=getenv("EROFS_META_LOG");
  if (!n || !(out=fopen(n,"w"))) abort();
 }
 fprintf(out,"%s ",tag);emit((const unsigned char*)p,strlen(p));
}
int lchown(const char *p,uid_t u,gid_t g) {
 start("O",p);fprintf(out," %u %u\n",u,g);return ferror(out)?-1:0;
}
int lsetxattr(const char *p,const char *k,const void *v,size_t n,int flags) {
 start("X",p);fputc(' ',out);emit((const unsigned char*)k,strlen(k)); fputc(' ',out);emit(v,n);fputc('\n',out);return ferror(out)?-1:0;
}
