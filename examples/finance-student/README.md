# Example: Student finance tracker — before / after


| Before | After |
|---|---|
| ![Before](before.png) | ![After](after.png) |

*Real Flutter renders from [`../flutter_app/`](../flutter_app/) (`lib/screens.dart` after, `lib/before_screens.dart` before); score is a `ui-audit` rubric estimate, not a measurement of a running app.*

## Before — audit score 47/100

```dart
ListView(children: [
  for (final tx in transactions)
    Container(
      margin: EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        boxShadow: [BoxShadow(blurRadius: 8, color: Colors.grey)],
      ),
      child: ListTile(
        leading: CircleAvatar(backgroundColor: Colors.primaries[tx.id % 18]),
        title: Text(tx.name, style: TextStyle(fontSize: 14)),
        subtitle: Text(tx.date, style: TextStyle(fontSize: 11, color: Colors.grey)),
        trailing: Text('-Rp${tx.amount}',
            style: TextStyle(color: Colors.red, fontSize: 14)),
      ),
    ),
])
```

Slop tells: rainbow avatars, shadow on every row, 11sp subtitle
(gray on white fails AA), amounts not aligned, no empty state —
a new user sees a blank screen.

## After — audit score 90/100

```dart
transactions.isEmpty
    ? EmptyState(
        icon: Icons.receipt_long_outlined,
        message: 'Belum ada transaksi bulan ini',
        actionLabel: 'Catat pengeluaran',
        onAction: () {},
      )
    : ListView.separated(
        padding: EdgeInsets.all(AppTokens.spaceMd),
        itemCount: transactions.length,
        separatorBuilder: (_, __) => Divider(
            height: 1, indent: 56,
            color: Theme.of(context).colorScheme.outlineVariant),
        itemBuilder: (context, i) {
          final tx = transactions[i];
          return ListTile(
            contentPadding: EdgeInsets.zero,
            leading: CircleAvatar(
              backgroundColor:
                  Theme.of(context).colorScheme.primaryContainer,
              child: Icon(tx.icon,
                  color: Theme.of(context).colorScheme.onPrimaryContainer),
            ),
            title: Text(tx.name),
            subtitle: Text(tx.date,
                style: TextStyle(
                    color: Theme.of(context)
                        .colorScheme
                        .onSurfaceVariant)),
            trailing: Text(
              '-Rp${NumberFormat.decimalPattern('id_ID').format(tx.amount)}',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
          );
        },
      )
```

What changed: one token-derived avatar color, flat rows with inset
separators, theme typography (subtitle passes AA), tabular amounts
right-aligned, designed empty state with the filling action.
