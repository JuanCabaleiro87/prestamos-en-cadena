import { GroupList } from '@/components/groups/group-list';

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 px-4 py-8">
      <h1 className="text-3xl font-semibold tracking-tight">Tus grupos</h1>
      <GroupList />
    </main>
  );
}
