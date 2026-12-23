# Example: Laundry order tracking — before / after

Order-status screen (the CareKicks pattern, public version).


| Before | After |
|---|---|
| ![Before](before.png) | ![After](after.png) |

*Real Flutter renders from [`../flutter_app/`](../flutter_app/) (`lib/screens.dart` after, `lib/before_screens.dart` before); score is a `ui-audit` rubric estimate, not a measurement of a running app.*

## Before — audit score 52/100

```dart
Column(children: [
  Text('Status Pesanan', style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
  SizedBox(height: 20),
  Chip(label: Text('SEDANG DIPROSES'), backgroundColor: Colors.orange),
  SizedBox(height: 15),
  LinearProgressIndicator(value: 0.6, color: Colors.deepPurple),
  SizedBox(height: 15),
  Text('Estimasi selesai: Besok, 16.00', style: TextStyle(fontSize: 13)),
  Spacer(),
  ElevatedButton(onPressed: () {}, child: Text('Hubungi Admin')),
  TextButton(onPressed: () {}, child: Text('Batalkan Pesanan')),
])
```

Slop tells: status conveyed by chip color + progress bar with no
steps, deep-purple accent unrelated to brand, 15/20dp off-grid gaps,
destructive action styled like a normal link with no confirmation.

## After — audit score 91/100

```dart
Padding(
  padding: EdgeInsets.all(AppTokens.spaceMd),
  child: Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Text('Pesanan #A-128', style: Theme.of(context).textTheme.titleMedium),
      SizedBox(height: AppTokens.spaceLg),
      OrderStepper(
        steps: ['Diterima', 'Dicuci', 'Disetrika', 'Siap diambil'],
        current: 1,
      ),
      SizedBox(height: AppTokens.spaceMd),
      Text('Estimasi selesai besok, 16.00',
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              color: Theme.of(context).colorScheme.onSurfaceVariant)),
      Spacer(),
      FilledButton(
        onPressed: () {},
        child: Text('Chat admin'),
      ),
      SizedBox(height: AppTokens.spaceSm),
      OutlinedButton(
        onPressed: confirmCancel, // shows confirmation dialog
        style: OutlinedButton.styleFrom(
            foregroundColor: Theme.of(context).colorScheme.error),
        child: Text('Batalkan pesanan'),
      ),
    ],
  ),
)
```

What changed: named steps instead of a mystery progress bar (status
readable without color), one primary action, destructive action
outlined-red with confirmation, token spacing, sentence-case copy.
